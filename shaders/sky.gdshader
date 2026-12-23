shader_type sky;

// A stormy dusk: heaped mauve cloud, a sour khaki glow behind the castle, a few teal gaps.
// The clouds are painted offline by tools/art/sky.py; here they get their colour and drift.

uniform sampler2D clouds_far : filter_linear, repeat_enable; // red how lit, green how thick
uniform sampler2D clouds_middle : filter_linear, repeat_enable;
uniform sampler2D clouds_roof : filter_linear, repeat_enable;

uniform vec3 deep : source_color = vec3(0.150, 0.140, 0.265);
uniform vec3 shade : source_color = vec3(0.255, 0.230, 0.375);
uniform vec3 body : source_color = vec3(0.400, 0.345, 0.470);
uniform vec3 lit : source_color = vec3(0.610, 0.535, 0.590);
uniform vec3 glow : source_color = vec3(0.580, 0.530, 0.360);
uniform vec3 gap : source_color = vec3(0.250, 0.385, 0.360);
/// Turns per second of the nearest clouds around the horizon.
uniform float drift = 0.00022;

const vec2 GLOW = vec2(-0.02, 0.40); // just behind the castle: radians east of north, and up

vec3 cloud_colour(float tone, float halo) {
	vec3 colour = mix(deep, shade, smoothstep(0.10, 0.32, tone));
	colour = mix(colour, body, smoothstep(0.32, 0.58, tone));
	colour = mix(colour, lit, smoothstep(0.60, 0.92, tone));
	return mix(colour, mix(shade, glow, smoothstep(0.15, 0.8, tone)), halo * 0.75);
}

void sky() {
	vec3 d = normalize(EYEDIR);
	float east = atan(d.x, -d.z);
	float up = asin(clamp(d.y, -1.0, 1.0));
	vec2 uv = vec2(east / TAU + 0.5, 1.0 - (degrees(up) + 4.0) / 90.0);

	float halo = exp(-dot(vec2(east, up) - GLOW, (vec2(east, up) - GLOW) * vec2(5.0, 7.0)));
	// Low gaps between the clouds show only more mist; higher ones open onto clear sky.
	float open = smoothstep(0.36, 0.60, up);
	vec3 colour = mix(mix(shade, body, 0.55), mix(shade, gap, 0.80), open);
	colour = mix(colour, glow * 0.92, halo * 0.80 * open);

	vec2 c = textureLod(clouds_roof, uv + vec2(TIME * drift * 0.6, 0.0), 0.0).rg;
	colour = mix(colour, cloud_colour(c.r * 0.82, halo * 0.8), smoothstep(0.25, 0.75, c.g));
	c = textureLod(clouds_far, uv + vec2(TIME * drift * 0.45, 0.0), 0.0).rg;
	// The far bank is muted except right behind the castle, so it never glares through a gap.
	colour = mix(colour, cloud_colour(mix(0.13 + c.r * 0.58, 0.04 + c.r * 0.94, smoothstep(0.70, 0.97, halo)), halo), smoothstep(0.25, 0.75, c.g) * 0.88);
	c = textureLod(clouds_middle, uv + vec2(TIME * drift, 0.0), 0.0).rg;
	colour = mix(colour, cloud_colour(c.r, halo * 0.7), smoothstep(0.25, 0.75, c.g));

	// Straight up the pattern would pinch, so let it dissolve into dark overcast.
	colour = mix(colour, mix(deep, shade, 0.7), smoothstep(0.95, 1.32, up));
	colour *= mix(0.66, 1.0, smoothstep(-0.3, 0.95, cos(east)));
	COLOR = colour;
}
