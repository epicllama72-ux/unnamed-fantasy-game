shader_type spatial;
render_mode cull_disabled, specular_disabled, world_vertex_coords;

// Trees and bushes. Vertex colours: red baked shading, green sway, blue tone, alpha card width / 4 m.

#define OPEN_AIR
#include "res://shaders/painted.gdshaderinc"

uniform sampler2D surface : filter_nearest_mipmap, repeat_disable; // red tone, alpha cut-out
uniform vec3 tone_dark : source_color = vec3(0.03, 0.05, 0.03);
uniform vec3 tone_mid : source_color = vec3(0.13, 0.18, 0.09);
uniform vec3 tone_light : source_color = vec3(0.29, 0.33, 0.15);
uniform vec3 tint_far : source_color = vec3(0.12, 0.22, 0.20);
uniform bool cut_out = true;
uniform bool face_camera = false;
uniform float wind = 0.22;
// Only drawn between these distances from the player, so detail levels swap tree by tree.
uniform float show_from = 0.0;
uniform float show_to = 100000.0;

varying vec4 baked;
varying vec3 soft_normal;
varying float tree_tone;

float hash(vec2 p) {
	vec3 q = fract(vec3(p.xyx) * 0.1031);
	q += dot(q, q.yzx + 33.33);
	return fract((q.x + q.y) * q.z);
}

void vertex() {
	vec3 root = MODEL_MATRIX[3].xyz;
	tree_tone = hash(floor(root.xz * 3.0));
	baked = COLOR;
	soft_normal = normalize(NORMAL);

	vec3 p = VERTEX;
	if (face_camera) {
		vec2 corner = vec2(UV.x - 0.5, 0.5 - UV.y) * COLOR.a * 4.0;
		vec3 centre = p - mat3(MODEL_MATRIX) * vec3(corner, 0.0);
		float grown = length(MODEL_MATRIX[1].xyz);
		p = centre + (INV_VIEW_MATRIX[0].xyz * corner.x + INV_VIEW_MATRIX[1].xyz * corner.y) * grown;
	}
	float gust = sin(TIME * 0.9 + root.x * 0.05 + root.z * 0.07) * 0.6 + sin(TIME * 2.3 + p.x * 0.4 + p.y * 0.6) * 0.4;
	p.xz += vec2(0.8, 0.35) * gust * wind * COLOR.g;

	float away = distance(root.xz, player_position.xz) + (tree_tone - 0.5) * 9.0;
	if (away < show_from || away >= show_to) {
		p = root; // every corner in one spot: nothing to draw
	}
	VERTEX = p;
	world_pos = p;
}

void fragment() {
	vec4 s = cut_out ? texture(surface, UV) : vec4(0.62);
	float dist = distance(world_pos, CAMERA_POSITION_WORLD);
	if (cut_out) {
		// Leaves within arm's reach thin out to nothing, or a single one would fill the screen.
		float reach = smoothstep(1.1, 3.0, dist);
		ALPHA = hash(FRAGCOORD.xy) < reach ? s.a : 0.0;
		ALPHA_SCISSOR_THRESHOLD = 0.42;
	}
	brush = clamp(s.r * 0.7 + baked.b * 0.4 - 0.05, 0.0, 1.0);
	float tone = s.r * 0.78 + (baked.b - 0.5) * 0.30 + (tree_tone - 0.5) * 0.22 + (baked.r - 0.55) * 0.45;
	vec3 colour = ramp3(tone_dark, tone_mid, tone_light, tone);
	ALBEDO = mix(colour, colour * 0.35 + tint_far * (0.35 + 0.6 * tone), smoothstep(50.0, 260.0, dist) * 0.7);
	AO = baked.r;
	AO_LIGHT_AFFECT = 0.6;
	ROUGHNESS = 1.0;
	NORMAL = normalize((VIEW_MATRIX * vec4(soft_normal, 0.0)).xyz);
	FOG = haze(world_pos, CAMERA_POSITION_WORLD, TIME);
}

void light() {
	float shade = reach_of(LIGHT_IS_DIRECTIONAL, world_pos, TIME) * (LIGHT_IS_DIRECTIONAL ? 1.0 : 1.7);
	// A little light leaks through leaves from behind.
	float through = pow(max(dot(-NORMAL, LIGHT), 0.0), 2.0) * 0.12;
	DIFFUSE_LIGHT += (painted_light(NORMAL, LIGHT, LIGHT_COLOR, ATTENUATION) + through * ATTENUATION * LIGHT_COLOR / PI) * shade;
}
