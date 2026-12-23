shader_type spatial;
render_mode unshaded, cull_disabled, world_vertex_coords, shadows_disabled;

// A painted flame on a card that turns to face you: five flat colours and no soft edges.

instance uniform float held = 0.0; // 1 for the torch in hand, which draws over everything
instance uniform float seed = 0.0;
instance uniform float ghostly = 0.0; // 1 for the cold fire the dead burn

uniform vec3 pale : source_color = vec3(1.0, 0.94, 0.72);
uniform vec3 yellow : source_color = vec3(1.0, 0.82, 0.38);
uniform vec3 amber : source_color = vec3(1.0, 0.61, 0.20);
uniform vec3 orange : source_color = vec3(0.91, 0.38, 0.12);
uniform vec3 red : source_color = vec3(0.66, 0.20, 0.10);

const vec3 GHOST[5] = { vec3(0.863, 1.0, 0.925), vec3(0.592, 0.925, 0.816), vec3(0.322, 0.769, 0.698), vec3(0.145, 0.584, 0.565), vec3(0.075, 0.412, 0.416) };

float hash(vec2 p) {
	vec3 q = fract(vec3(p.xyx) * 0.1031);
	q += dot(q, q.yzx + 33.33);
	return fract((q.x + q.y) * q.z);
}

float noise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1.0, 0.0)), f.x), mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), f.x), f.y);
}

void vertex() {
	vec3 base = MODEL_MATRIX[3].xyz;
	float wide = length(MODEL_MATRIX[0].xyz);
	float tall = length(MODEL_MATRIX[1].xyz);
	vec3 up = normalize(vec3(0.0, 1.0, 0.0) + MODEL_MATRIX[1].xyz / tall * 0.4);
	vec3 right = normalize(cross(up, CAMERA_POSITION_WORLD - base));
	VERTEX = base + right * (UV.x - 0.5) * wide + up * (0.96 - UV.y) * tall;
	vec4 clip = PROJECTION_MATRIX * (VIEW_MATRIX * vec4(VERTEX, 1.0));
	clip.z = mix(clip.z, clip.w, 0.9 * held);
	POSITION = clip;
}

void fragment() {
	vec2 p = vec2(UV.x * 2.0 - 1.0, 1.0 - UV.y);
	float t = TIME * 1.5 + seed * 17.0;
	// The whole flame leans and licks, more the higher it gets.
	p.x += (noise(vec2(p.y * 2.4 - t * 1.6, seed + 3.0)) - 0.5) * 0.80 * p.y;
	float width = 0.74 * sqrt(clamp(p.y * 5.0 + 0.35, 0.0, 1.0)) * pow(clamp(1.02 - p.y, 0.0, 1.0), 0.66);
	float lick = noise(vec2(p.x * 3.4 + seed, p.y * 2.7 - t * 2.3)) * 0.60 + noise(vec2(p.x * 8.0, p.y * 6.0 - t * 3.9)) * 0.40;
	float heat = (1.0 - abs(p.x) / max(width, 0.01)) * 0.95 + (lick - 0.5) * 1.9 - p.y * 0.36 + 0.10;
	if (heat < 0.10 || p.y > 0.99) {
		discard;
	}
	int step_up = int(heat > 0.20) + int(heat > 0.38) + int(heat > 0.62) + int(heat > 0.88);
	vec3 warm[5] = { red, orange, amber, yellow, pale };
	ALBEDO = ghostly > 0.5 ? pow(GHOST[4 - step_up], vec3(2.2)) : warm[step_up];
}
