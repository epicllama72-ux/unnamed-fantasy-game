// What the land looks like from above. The terrain paints itself with this and the grass
// asks for the same colour at its roots, so the two always blend.

uniform sampler2D height_map : filter_nearest, repeat_disable;
uniform sampler2D ground_map : filter_linear, repeat_disable; // road, leafiness, forest
uniform sampler2D relief_map : filter_linear, repeat_disable; // hollows, fields, water
uniform sampler2D dabs : filter_nearest_mipmap, repeat_enable;

group_uniforms grass;
uniform vec3 grass_dark : source_color = vec3(0.110, 0.165, 0.085);
uniform vec3 grass_mid : source_color = vec3(0.215, 0.295, 0.125);
uniform vec3 grass_light : source_color = vec3(0.400, 0.430, 0.190);
group_uniforms fields;
uniform vec3 field_dark : source_color = vec3(0.250, 0.320, 0.125);
uniform vec3 field_mid : source_color = vec3(0.420, 0.460, 0.180);
uniform vec3 field_light : source_color = vec3(0.590, 0.570, 0.270);
group_uniforms woods;
uniform vec3 litter_dark : source_color = vec3(0.070, 0.095, 0.065);
uniform vec3 litter_mid : source_color = vec3(0.130, 0.160, 0.100);
uniform vec3 litter_light : source_color = vec3(0.250, 0.230, 0.125);
group_uniforms;

// Metres covered by one repeat of the dab texture, at three scales.
const float NEAR_DABS = 7.0;
const float MID_DABS = 38.0;
const float FAR_DABS = 210.0;

float ground_texel(vec2 xz) {
	return texelFetch(height_map, clamp(ivec2(round(xz + 1023.5)), ivec2(0), ivec2(2047)), 0).r;
}

float ground_height(vec2 xz) {
	vec2 p = clamp(xz + 1023.5, vec2(0.0), vec2(2045.99));
	ivec2 i = ivec2(p);
	vec2 f = fract(p);
	float a = texelFetch(height_map, i, 0).r;
	float b = texelFetch(height_map, i + ivec2(1, 0), 0).r;
	float c = texelFetch(height_map, i + ivec2(0, 1), 0).r;
	float d = texelFetch(height_map, i + ivec2(1, 1), 0).r;
	return mix(mix(a, b, f.x), mix(c, d, f.x), f.y);
}

// Metres from the side of the nearest road, negative while on it.
float road_edge(vec3 ground) {
	return (1.0 - ground.r) * 16.0 - 2.0;
}

vec3 soil_colour(vec3 ground, vec3 relief, vec3 near_dabs, vec3 mid_dabs, vec3 far_dabs, float close) {
	float tone = mix(mid_dabs.r, near_dabs.r, 0.30 + 0.30 * close) * 0.75 + far_dabs.b * 0.25;
	vec3 colour = ramp3(grass_dark, grass_mid, grass_light, tone * 0.85);
	colour = mix(colour, ramp3(field_dark, field_mid, field_light, tone), smoothstep(0.25, 0.6, relief.g + (mid_dabs.g - 0.5) * 0.5));
	return mix(colour, ramp3(litter_dark, litter_mid, litter_light, tone * 0.9), smoothstep(0.25, 0.7, ground.b + (near_dabs.b - 0.5) * 0.4));
}
