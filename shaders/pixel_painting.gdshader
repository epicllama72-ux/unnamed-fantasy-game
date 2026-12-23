shader_type canvas_item;

// Turns the small 3D render into a limited-palette painting: neighbouring pixels are pooled
// into flat brush marks, then each one is snapped to the nearest palette colour.

uniform sampler2D screen : hint_screen_texture, filter_nearest, repeat_disable;
uniform sampler2D clusters : filter_nearest, repeat_enable;
uniform vec3 palette_lab[96];
uniform vec3 palette_rgb[96];
uniform int palette_size = 0;
uniform int brush_size : hint_range(0, 3) = 1;
uniform float dither : hint_range(0.0, 1.0) = 0.6;
/// Reddens the edges when the player is hurt.
uniform float pain : hint_range(0.0, 1.0) = 0.0;
/// Fades the picture out, one palette step at a time.
uniform float dark : hint_range(0.0, 1.0) = 0.0;

vec3 to_oklab(vec3 c) {
	c = mix(c / 12.92, pow((c + 0.055) / 1.055, vec3(2.4)), step(0.04045, c));
	float l = pow(max(0.4122214708 * c.r + 0.5363325363 * c.g + 0.0514459929 * c.b, 0.0), 1.0 / 3.0);
	float m = pow(max(0.2119034982 * c.r + 0.6806995451 * c.g + 0.1073969566 * c.b, 0.0), 1.0 / 3.0);
	float s = pow(max(0.0883024619 * c.r + 0.2817188376 * c.g + 0.6299787005 * c.b, 0.0), 1.0 / 3.0);
	return vec3(0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s,
			1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s,
			0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s);
}

// Kuwahara filter: of the four squares touching this pixel, use the average of the calmest.
vec3 brushed(ivec2 p, ivec2 limit) {
	if (brush_size == 0) {
		return texelFetch(screen, p, 0).rgb;
	}
	vec3 best = vec3(0.0);
	float calm = 1e9;
	for (int q = 0; q < 4; q++) {
		ivec2 dir = ivec2((q & 1) * 2 - 1, (q >> 1) * 2 - 1);
		vec3 sum = vec3(0.0);
		vec3 squares = vec3(0.0);
		float n = 0.0;
		for (int y = 0; y <= brush_size; y++) {
			for (int x = 0; x <= brush_size; x++) {
				vec3 c = texelFetch(screen, clamp(p + dir * ivec2(x, y), ivec2(0), limit), 0).rgb;
				sum += c;
				squares += c * c;
				n += 1.0;
			}
		}
		sum /= n;
		vec3 spread = squares / n - sum * sum;
		float s = spread.r + spread.g + spread.b;
		if (s < calm) {
			calm = s;
			best = sum;
		}
	}
	return best;
}

void fragment() {
	ivec2 p = ivec2(FRAGCOORD.xy);
	vec3 c = brushed(p, textureSize(screen, 0) - 1);
	if (pain + dark > 0.0) {
		vec2 out_there = (vec2(p) / vec2(textureSize(screen, 0)) - 0.5) * 2.0;
		c = mix(c, vec3(0.42, 0.05, 0.06), pain * smoothstep(0.55, 1.35, length(out_there)) * 0.85);
		c *= 1.0 - dark;
	}
	if (palette_size > 1) {
		vec3 lab = to_oklab(clamp(c, 0.0, 1.0));
		const vec3 weight = vec3(1.0, 1.35, 1.35);
		int first = 0;
		int second = 0;
		float d1 = 1e9;
		float d2 = 1e9;
		for (int i = 0; i < palette_size; i++) {
			vec3 d = (lab - palette_lab[i]) * weight;
			float dist = dot(d, d);
			if (dist < d1) {
				d2 = d1;
				second = first;
				d1 = dist;
				first = i;
			} else if (dist < d2) {
				d2 = dist;
				second = i;
			}
		}
		// How far this colour leans toward the runner-up decides how often it wins the dither.
		vec3 span = (palette_lab[second] - palette_lab[first]) * weight;
		float lean = clamp(dot((lab - palette_lab[first]) * weight, span) / max(dot(span, span), 1e-6), 0.0, 0.5);
		// Only blend neighbours. Mixing two very different colours would read as noise.
		lean *= 1.0 - smoothstep(0.055, 0.11, length(span));
		float threshold = texelFetch(clusters, p % 256, 0).r;
		c = palette_rgb[lean * dither > threshold ? second : first];
	}
	COLOR = vec4(c, 1.0);
}
