shader_type spatial;
render_mode cull_disabled, specular_disabled, world_vertex_coords;

// Grass and bracken. A fixed patch of tufts is wrapped around the player like a treadmill:
// each one keeps its place in the world until it falls out of range, then moves to the far side.

#define OPEN_AIR
#include "res://shaders/painted.gdshaderinc"
#include "res://shaders/ground_colour.gdshaderinc"

uniform sampler2D leaf : filter_nearest_mipmap, repeat_disable; // red tone, alpha cut-out
uniform float patch_size = 64.0; // metres across; must match the scattering script
uniform float height = 0.42;
uniform float width = 0.55;
uniform float wind = 0.09;
/// 0 takes the colour of the ground, 1 uses the tones below.
uniform float own_colour : hint_range(0.0, 1.0) = 0.0;
uniform vec3 tone_dark : source_color = vec3(0.16, 0.08, 0.05);
uniform vec3 tone_mid : source_color = vec3(0.36, 0.19, 0.10);
uniform vec3 tone_light : source_color = vec3(0.56, 0.34, 0.17);
/// Grows only in patches this wide, or everywhere if 0.
uniform float patches = 0.0;
uniform float patch_cover : hint_range(0.0, 1.0) = 0.4;
/// How much it likes the shade of trees, -1 .. 1.
uniform float shade_loving : hint_range(-1.0, 1.0) = -0.6;

varying vec3 root_colour;
varying float tuft_tone;
varying float tip;

float hash(vec2 p) {
	vec3 q = fract(vec3(p.xyx) * 0.1031);
	q += dot(q, q.yzx + 33.33);
	return fract((q.x + q.y) * q.z);
}

float soft_noise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y);
}

void vertex() {
	vec2 home = MODEL_MATRIX[3].xz;
	vec2 at = home + floor((player_position.xz - home) / patch_size + 0.5) * patch_size;
	float away = distance(at, player_position.xz);
	float luck = hash(floor(at * 7.0));
	vec2 map_uv = (at + 1024.0) / 2048.0;
	vec3 ground = textureLod(ground_map, map_uv, 0.0).rgb;
	vec3 relief = textureLod(relief_map, map_uv, 0.0).rgb;
	float y = ground_height(at);
	float steep = length(vec2(ground_height(at + vec2(1.0, 0.0)) - y, ground_height(at + vec2(0.0, 1.0)) - y));

	float size = smoothstep(0.15, 1.6, road_edge(ground) - luck * 0.8);
	size *= 1.0 - smoothstep(0.62, 0.85, steep);
	size *= 1.0 - smoothstep(0.78, 0.88, relief.b);
	float shade = smoothstep(0.2, 0.8, ground.b);
	size *= clamp(1.0 + shade_loving * mix(-1.0, 1.0, shade) * 0.9, 0.0, 1.0);
	if (patches > 0.0) {
		float where = soft_noise(at / patches) * 0.7 + soft_noise(at / patches * 2.7) * 0.3;
		size *= smoothstep(1.0 - patch_cover, 1.12 - patch_cover, where);
	}
	size *= 1.0 - smoothstep(0.36, 0.5, away / patch_size);
	size *= 0.65 + 0.7 * luck;

	// Each tuft is one card that turns to face you, staying upright.
	vec3 right = normalize(vec3(INV_VIEW_MATRIX[0].x, 0.0, INV_VIEW_MATRIX[0].z));
	tip = 1.0 - UV.y;
	vec3 p = vec3(at.x, y - 0.03, at.y) + right * (UV.x - 0.5) * width * size * (luck > 0.5 ? 1.0 : -1.0);
	p.y += tip * height * size;
	float gust = sin(TIME * 1.4 + at.x * 0.35 + at.y * 0.22) + 0.5 * sin(TIME * 3.7 + at.x * 1.3);
	p.xz += (vec2(0.9, 0.3) * gust * wind + (vec2(luck, hash(at)) - 0.5) * 0.35) * tip * height * size;
	if (size < 0.12) {
		p = vec3(at.x, y - 1.0, at.y);
	}
	VERTEX = p;
	NORMAL = vec3(0.0, 1.0, 0.0);
	world_pos = p;
	tuft_tone = luck;

	vec3 near_dabs = textureLod(dabs, at / NEAR_DABS, 0.0).rgb;
	vec3 mid_dabs = textureLod(dabs, at / MID_DABS + 0.31, 0.0).rgb;
	vec3 far_dabs = textureLod(dabs, at / FAR_DABS + 0.77, 0.0).rgb;
	root_colour = soil_colour(ground, relief, near_dabs, mid_dabs, far_dabs, 1.0);
}

void fragment() {
	vec4 s = texture(leaf, UV);
	ALPHA = s.a;
	ALPHA_SCISSOR_THRESHOLD = 0.4;
	brush = s.r;
	vec3 own = ramp3(tone_dark, tone_mid, tone_light, s.r * 0.7 + (tuft_tone - 0.5) * 0.5 + tip * 0.2);
	vec3 blended = root_colour * (0.62 + 0.55 * tip + 0.45 * (s.r - 0.5) + 0.25 * (tuft_tone - 0.5));
	ALBEDO = mix(blended, own, own_colour);
	AO = 0.55 + 0.45 * tip;
	AO_LIGHT_AFFECT = 0.5;
	ROUGHNESS = 1.0;
	NORMAL = normalize((VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz);
	FOG = haze(world_pos, CAMERA_POSITION_WORLD, TIME);
}

void light() {
	float shade = reach_of(LIGHT_IS_DIRECTIONAL, world_pos, TIME);
	DIFFUSE_LIGHT += painted_light(NORMAL, LIGHT, LIGHT_COLOR, ATTENUATION) * shade;
}
