// Buildings, props and held items. A greyscale surface texture picks between three
// palette colours; vertex colours carry baked shading (red) and per-part tone (blue).

#include "res://shaders/painted.gdshaderinc"

uniform sampler2D surface : filter_nearest_mipmap, repeat_enable; // red tone, green relief
uniform vec3 tone_dark : source_color = vec3(0.1);
uniform vec3 tone_mid : source_color = vec3(0.4);
uniform vec3 tone_light : source_color = vec3(0.7);
uniform float tile_size = 4.0; // metres covered by one repeat of the texture
uniform float part_variation : hint_range(0.0, 1.0) = 0.25;
/// How strongly the surface texture shows.
uniform float grain : hint_range(0.0, 1.0) = 0.85;
uniform float relief : hint_range(0.0, 3.0) = 0.8;
uniform float gloss : hint_range(0.0, 1.0) = 0.0;
uniform vec3 glow : source_color = vec3(0.0);
uniform float glow_strength = 0.0;
uniform bool flicker = false;
/// How far the surface cuts through mist and distance, so landmarks carry across the valley.
uniform float stands_out : hint_range(0.0, 1.0) = 0.0;

/// 1 for things in the player's hands: squeezed toward the lens so walls never cut into them.
instance uniform float held = 0.0;
/// A colour laid over the whole thing for a moment: white when struck, blue when frozen.
instance uniform vec4 wash : source_color = vec4(0.0);

#ifdef GHOST
/// 1 solid .. 0 nothing but a few cold specks.
instance uniform float substance = 1.0;
#endif

varying vec3 baked;
varying float in_hand;

void vertex() {
	world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	baked = COLOR.rgb;
	in_hand = held;
	vec4 clip = PROJECTION_MATRIX * (MODELVIEW_MATRIX * vec4(VERTEX, 1.0));
	clip.z = mix(clip.z, clip.w, 0.9 * held);
	POSITION = clip;
}

void fragment() {
#ifdef CUT_OUT
	vec2 uv = UV;
	vec4 picture = texture(surface, uv);
	vec2 s = picture.rg;
	ALPHA = picture.a;
	ALPHA_SCISSOR_THRESHOLD = 0.35;
#else
	vec2 uv = UV / tile_size;
	vec2 s = texture(surface, uv).rg;
#endif
	brush = mix(0.5, s.r, clamp(grain * 1.2, 0.0, 1.0));

#ifdef GHOST
	vec2 cell = floor(FRAGCOORD.xy);
	float speck = fract(sin(dot(cell + floor(TIME * 9.0) * 17.0, vec2(12.9898, 78.233))) * 43758.5453);
	if (speck > mix(0.16, 1.01, substance)) {
		discard;
	}
#endif

	float px = 1.0 / 256.0;
	float dist = distance(world_pos, CAMERA_POSITION_WORLD);
	vec2 slope = vec2(s.g - texture(surface, uv + vec2(px, 0.0)).g, s.g - texture(surface, uv + vec2(0.0, px)).g);
	NORMAL = normalize(NORMAL + (TANGENT * slope.x + BINORMAL * slope.y) * relief * (1.0 - smoothstep(20.0, 60.0, dist)));

	float tone = 0.425 + (s.r - 0.5) * grain + (baked.b - 0.5) * part_variation + (baked.r - 0.6) * 0.35;
	ALBEDO = ramp3(tone_dark, tone_mid, tone_light, tone) * mix(0.55, 1.0, baked.r);
	AO = baked.r;
	AO_LIGHT_AFFECT = 0.35;
	IRRADIANCE = gloom(world_pos);
	ROUGHNESS = 1.0;
	float pulse = flicker ? 0.82 + 0.18 * sin(TIME * 7.0 + baked.b * 40.0) * sin(TIME * 3.1 + baked.b * 17.0) : 1.0;
	EMISSION = glow * glow_strength * pulse + wash.rgb * wash.a * 0.55;
	ALBEDO = mix(ALBEDO, wash.rgb, wash.a);
#ifdef GHOST
	EMISSION += paint(vec3(0.15, 0.58, 0.56)) * (1.0 - substance) * 0.9;
#endif
	FOG = haze(world_pos, CAMERA_POSITION_WORLD, TIME);
	// Lit windows and fires cut through the haze.
	FOG.a *= 1.0 - max(stands_out, 0.75 * step(0.001, glow_strength));
}

void light() {
	// Hands sit right beside the torch, so they never need the extra light.
	float shade = reach_of(LIGHT_IS_DIRECTIONAL, world_pos, TIME);
	shade = LIGHT_IS_DIRECTIONAL ? shade : mix(shade, 1.0, in_hand);
	float strength = LIGHT_IS_DIRECTIONAL ? ATTENUATION * shade : soften(ATTENUATION * shade);
	DIFFUSE_LIGHT += painted_light(NORMAL, LIGHT, LIGHT_COLOR, strength);
	if (gloss > 0.0) {
		float glint = pow(max(dot(NORMAL, normalize(LIGHT + VIEW)), 0.0), 22.0);
		DIFFUSE_LIGHT += step(0.35, glint + brush * 0.12) * gloss * strength * LIGHT_COLOR / PI;
	}
}
