shader_type spatial;
render_mode unshaded, blend_add, cull_disabled, depth_draw_never, shadows_disabled, world_vertex_coords;

// A shaft of late sun, drawn on a card that turns edge-on to nobody: it always shows you its face.
uniform vec3 colour : source_color = vec3(0.78, 0.70, 0.68);
uniform float strength = 0.16;
/// Where it lands and which way it comes from, in world space.
uniform vec3 foot = vec3(0.0);
uniform vec3 toward_sun = vec3(-0.52, 0.72, 0.62);
uniform float far = 420.0;
uniform float wide = 46.0;
uniform float offset = 0.0;

void vertex() {
	vec3 along = normalize(toward_sun);
	vec3 middle = foot + along * (1.0 - UV.y) * far;
	vec3 across = normalize(cross(along, CAMERA_POSITION_WORLD - middle));
	VERTEX = middle + across * ((UV.x - 0.5) * wide + offset);
}

void fragment() {
	float side = 1.0 - abs(UV.x * 2.0 - 1.0);
	float up = 1.0 - UV.y;
	// Fades in out of the cloud and fades out just before the ground.
	float body = smoothstep(0.0, 0.55, side) * smoothstep(1.0, 0.45, up) * smoothstep(0.0, 0.10, up);
	body *= 0.82 + 0.18 * sin(TIME * 0.3 + UV.x * 9.0 + offset);
	// Only from across the valley: up close it would be a smear on the rock behind.
	body *= smoothstep(120.0, 290.0, distance(CAMERA_POSITION_WORLD, foot));
	ALBEDO = colour * strength * body;
}
