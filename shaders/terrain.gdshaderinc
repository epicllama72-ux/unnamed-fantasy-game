// The land: soil, rock, snow, road and paving, drawn from the painted maps.

#define OPEN_AIR
#include "res://shaders/painted.gdshaderinc"
#include "res://shaders/ground_colour.gdshaderinc"

uniform sampler2D flagstone : source_color, filter_nearest_mipmap_anisotropic, repeat_enable;
uniform sampler2D rock : filter_nearest_mipmap, repeat_enable;

group_uniforms rock_faces;
uniform vec3 rock_dark : source_color = vec3(0.130, 0.120, 0.225);
uniform vec3 rock_mid : source_color = vec3(0.290, 0.265, 0.390);
uniform vec3 rock_light : source_color = vec3(0.500, 0.460, 0.560);
group_uniforms;
uniform float skirt_depth = 3.0;

group_uniforms snow;
uniform vec3 snow_dark : source_color = vec3(0.330, 0.330, 0.480);
uniform vec3 snow_mid : source_color = vec3(0.600, 0.590, 0.680);
uniform vec3 snow_light : source_color = vec3(0.930, 0.900, 0.860);
group_uniforms;

varying float is_skirt;

void vertex() {
	vec3 w = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	is_skirt = UV.x;
	w.y = ground_texel(w.xz) - UV.x * skirt_depth;
	VERTEX.y = w.y;
	world_pos = w;
	NORMAL = vec3(0.0, 1.0, 0.0);
}

#ifdef DOORWAYS
// Rectangles cut clean through the rock, in metres right of the king's gate and past it.
uniform vec4 doorways[2];

bool in_doorway(vec2 xz) {
	vec2 g = xz - GATE.xz;
	vec2 at = vec2(dot(g, vec2(-GATE_IN.y, GATE_IN.x)), dot(g, GATE_IN));
	for (int i = 0; i < 2; i++) {
		if (at.x > doorways[i].x && at.x < doorways[i].z && at.y > doorways[i].y && at.y < doorways[i].w) {
			return true;
		}
	}
	return false;
}
#endif

void fragment() {
	vec2 xz = world_pos.xz;
#ifdef DOORWAYS
	if (in_doorway(xz)) {
		discard;
	}
#endif
	float dist = distance(world_pos, CAMERA_POSITION_WORLD);

	// Widen the slope sample with distance so far mountains stay calm instead of sparkling.
	float e = clamp(dist * 0.007, 1.0, 9.0);
	vec3 n = normalize(vec3(ground_height(xz - vec2(e, 0.0)) - ground_height(xz + vec2(e, 0.0)), 2.0 * e,
			ground_height(xz - vec2(0.0, e)) - ground_height(xz + vec2(0.0, e))));

	vec2 map_uv = (xz + 1024.0) / 2048.0;
	vec3 ground = texture(ground_map, map_uv).rgb;
	vec3 relief = texture(relief_map, map_uv).rgb;

	vec3 near_dabs = texture(dabs, xz / NEAR_DABS).rgb;
	vec3 mid_dabs = texture(dabs, xz / MID_DABS + 0.31).rgb;
	vec3 far_dabs = texture(dabs, xz / FAR_DABS + 0.77).rgb;
	float close = 1.0 - smoothstep(18.0, 70.0, dist);
	brush = mix(mid_dabs.g, near_dabs.r, 0.35 + 0.4 * close);

	vec3 colour = soil_colour(ground, relief, near_dabs, mid_dabs, far_dabs, close);

	// Bare rock wherever the ground is too steep to hold soil.
	float steep = 1.0 - n.y + (mid_dabs.r - 0.5) * 0.12;
	float stony = smoothstep(0.235, 0.33, steep);
	vec3 side = abs(n);
	vec2 face = side.x > side.z ? vec2(world_pos.z, -world_pos.y) : vec2(world_pos.x, -world_pos.y);
	float small_facets = texture(rock, face / 17.0).r;
	vec2 big_uv = face / 92.0 + 0.4;
	float big_facets = texture(rock, big_uv).r;
	// Tilt the surface by the facet pattern so the light picks out chiselled planes.
	vec2 tilt = vec2(big_facets - texture(rock, big_uv + vec2(0.012, 0.0)).r, big_facets - texture(rock, big_uv + vec2(0.0, 0.012)).r);
	vec3 along = side.x > side.z ? vec3(0.0, 0.0, 1.0) : vec3(1.0, 0.0, 0.0);
	n = normalize(n + (along * tilt.x + vec3(0.0, -1.0, 0.0) * tilt.y) * 0.85 * stony);
	float strata = mix(small_facets, big_facets, clamp(0.35 + dist * 0.0012, 0.35, 0.8));
	vec3 stone = ramp3(rock_dark, rock_mid, rock_light, strata * 0.95 + (relief.r - 0.5) * 0.9 - 0.06);
	colour = mix(colour, stone, stony);

	// Snow on the great mountain: it fills the gullies and slides off anything too steep.
	float cold = world_pos.y + (big_facets - 0.5) * 120.0 + (relief.r - 0.55) * -150.0 + (mid_dabs.g - 0.5) * 34.0;
	float lies = smoothstep(238.0, 296.0, cold) * (1.0 - smoothstep(300.0, 400.0, distance(xz, GREAT_MOUNTAIN) + (mid_dabs.g - 0.5) * 60.0));
	lies *= smoothstep(0.86, 0.60, 1.0 - n.y + (small_facets - 0.5) * 0.20);
	colour = mix(colour, ramp3(snow_dark, snow_mid, snow_light, mid_dabs.r * 0.45 + strata * 0.40 + 0.20), smoothstep(0.35, 0.55, lies));

	// Water's edge: dark wet earth.
	colour = mix(colour, paint(vec3(0.15, 0.13, 0.12)), smoothstep(0.80, 0.93, relief.b + (near_dabs.r - 0.5) * 0.12));

	// Flagstones. `edge` is metres from the side of the road, negative while on it.
	float edge = (1.0 - ground.r) * 16.0 - 2.0;
	vec4 flag = texture(flagstone, xz / 4.4);
	// Seen edge on, the brushwork inside each stone turns to streaks: calm it and keep the joints dark.
	float edge_on = smoothstep(3.5, 13.0, dist);
	flag.rgb = mix(flag.rgb, textureLod(flagstone, xz / 4.4, 3.2).rgb, 0.8 * edge_on);
	flag.rgb *= mix(1.0, smoothstep(0.10, 0.40, flag.a), 0.65 * edge_on);
	// Greyer and cooler than it is painted, or full sun turns it to gold.
	flag.rgb = mix(vec3(dot(flag.rgb, vec3(0.30, 0.55, 0.15))), flag.rgb, 0.72) * vec3(0.97, 0.97, 1.06);
	float worn = edge + (near_dabs.r - 0.5) * 1.5 + (mid_dabs.g - 0.5) * 1.2;
	vec3 dirt = ramp3(paint(vec3(0.20, 0.14, 0.11)), paint(vec3(0.33, 0.27, 0.18)), paint(vec3(0.46, 0.40, 0.26)), near_dabs.g);
	colour = mix(colour, dirt, (1.0 - smoothstep(-0.2, 1.0, worn)) * 0.85);
	float laid = step(smoothstep(-1.5, 0.35, worn), flag.a * 0.98);
	float far_road = smoothstep(35.0, 120.0, dist);
	vec3 paving = mix(flag.rgb, paint(vec3(0.68, 0.60, 0.44)) * (0.8 + 0.4 * mid_dabs.r), far_road * 0.8);
	colour = mix(colour, paving, mix(laid, 1.0 - smoothstep(-0.6, 0.5, worn), far_road));

	ALBEDO = colour;
	AO = mix(1.0, clamp(relief.r * 1.5 + 0.05, 0.0, 1.0), 0.85);
	AO_LIGHT_AFFECT = 0.55;
	ROUGHNESS = 1.0;
	NORMAL = normalize((VIEW_MATRIX * vec4(n, 0.0)).xyz);
	FOG = haze(world_pos, CAMERA_POSITION_WORLD, TIME);
}

void light() {
	float shade = reach_of(LIGHT_IS_DIRECTIONAL, world_pos, TIME);
	DIFFUSE_LIGHT += painted_light(NORMAL, LIGHT, LIGHT_COLOR, ATTENUATION) * shade;
}
