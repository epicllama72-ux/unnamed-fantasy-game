shader_type spatial;
render_mode specular_disabled;

// Still, dark water with streaks of sky in it. Drawn solid: the bed never shows.

#define OPEN_AIR
#include "res://shaders/painted.gdshaderinc"

uniform sampler2D dabs : filter_nearest_mipmap, repeat_enable;
uniform vec3 deep : source_color = vec3(0.075, 0.115, 0.150);
uniform vec3 shallow : source_color = vec3(0.165, 0.225, 0.215);
uniform vec3 sky_low : source_color = vec3(0.330, 0.300, 0.420);
uniform vec3 sky_high : source_color = vec3(0.560, 0.530, 0.560);

void vertex() {
	world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec2 flow = vec2(TIME * 0.018, TIME * 0.004);
	float slow = texture(dabs, world_pos.xz * vec2(0.045, 0.16) + flow).r;
	float quick = texture(dabs, world_pos.xz * vec2(0.11, 0.37) - flow * 1.7).g;
	brush = slow * 0.6 + quick * 0.4;
	vec3 view = normalize(CAMERA_POSITION_WORLD - world_pos);
	float grazing = pow(1.0 - clamp(view.y, 0.0, 1.0), 2.5);
	vec3 colour = mix(deep, shallow, brush);
	colour = mix(colour, mix(sky_low, sky_high, brush), grazing * smoothstep(0.42, 0.62, brush) * 0.9 + grazing * 0.18);
	ALBEDO = vec3(0.0);
	EMISSION = colour * mix(0.55, 1.0, sun_break(world_pos, TIME));
	ROUGHNESS = 1.0;
	FOG = haze(world_pos, CAMERA_POSITION_WORLD, TIME);
}

void light() {
	// Only fires and torches leave a glitter on it; daylight is already in the colour.
	if (!LIGHT_IS_DIRECTIONAL) {
		DIFFUSE_LIGHT += vec3(0.0);
	}
}
