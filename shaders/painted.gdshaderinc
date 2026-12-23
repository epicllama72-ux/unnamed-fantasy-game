// The shared look. Every surface in the world includes this, so light, shade and distance
// are painted the same way on the ground, the trees and the buildings.

global uniform vec3 player_position;

varying vec3 world_pos;
varying float brush; // 0..1 dab pattern; breaks up the edge between light and shade

const vec2 CASTLE_XZ = vec2(-25.0, 40.0);
const vec2 GREAT_MOUNTAIN = vec2(-452.0, -44.0);
// The king's gate: where its threshold is, and which way leads into the mountain.
const vec3 GATE = vec3(-318.0, 76.0, 150.0);
const vec2 GATE_IN = vec2(-0.5, -0.8660254);

vec3 paint(vec3 srgb) {
	return pow(srgb, vec3(2.2));
}

vec3 ramp3(vec3 dark, vec3 mid, vec3 light, float t) {
	t = clamp(t, 0.0, 1.0) * 2.0;
	return t < 1.0 ? mix(dark, mid, t) : mix(mid, light, t - 1.0);
}

// How much of the open sky reaches a point: 1 outside, falling to 0 inside the king's tomb.
float daylight(vec3 p) {
#ifdef OPEN_AIR
	return 1.0; // the land, its trees and its water are never underground
#endif
	vec2 from_gate = p.xz - GATE.xz;
	float inward = dot(from_gate, GATE_IN);
	float sideways = abs(dot(from_gate, vec2(-GATE_IN.y, GATE_IN.x)));
	float above = p.y - GATE.y;
	if (inward < 0.0 || inward > 145.0 || sideways > 80.0 || above > 52.0 || (sideways > 20.0 && above > 3.0)) {
		return 1.0;
	}
	// It comes a long way in through the king's window, less through the door, hardly at all by the crack.
	return 1.0 - smoothstep(0.0, above > 20.0 ? 36.0 : sideways > 20.0 ? 7.0 : 20.0, inward);
}

// What little light there is underground, without a fire near: indigo below, sea-green in the king's rooms.
vec4 gloom(vec3 p) {
	vec3 tint = mix(vec3(0.085, 0.080, 0.150), vec3(0.055, 0.125, 0.140), smoothstep(6.0, 22.0, p.y - GATE.y));
	return vec4(tint, 1.0 - daylight(p));
}

// The valley sits under a break in the clouds. The crag and the outer woods stay in shade.
float sun_break(vec3 p, float time) {
	vec2 d = p.xz - vec2(8.0, 350.0);
	float valley = 1.0 - smoothstep(0.55, 1.2, length(d / vec2(245.0, d.y > 0.0 ? 345.0 : 215.0)));
	// Among the firs at the top of the valley it only finds the path.
	valley *= 1.0 - 0.85 * smoothstep(7.0, 19.0, abs(p.x)) * smoothstep(478.0, 530.0, p.z);
	// One last shaft of sun falls on the king's gate, and the snow above it catches the rest.
	vec2 g = p.xz - GATE.xz;
	float ahead = dot(g, GATE_IN);
	float aside = dot(g, vec2(-GATE_IN.y, GATE_IN.x));
	valley = max(valley, 1.0 * (1.0 - smoothstep(26.0, 58.0, length(vec2(aside * 0.85, max(ahead, -ahead * 0.55 - 14.0))) )));
	valley = max(valley, 0.80 * smoothstep(300.0, 430.0, p.y) * (1.0 - smoothstep(300.0, 420.0, distance(p.xz, GREAT_MOUNTAIN))));
	float drift = sin(p.x * 0.017 + time * 0.05) * sin(p.z * 0.013 - time * 0.036 + p.x * 0.006);
	return mix(0.26, 1.0, clamp(valley * (0.92 + 0.22 * drift), 0.0, 1.0)) * daylight(p);
}

// How strongly a light lands here. Fires count for more wherever the sun does not reach.
float reach_of(bool is_sun, vec3 p, float time) {
	float sun = sun_break(p, time);
	return is_sun ? sun : 1.0 + 2.3 * (1.0 - sun);
}

// Distance turns blue-green, then indigo; mauve mist pools around the foot of the crag.
vec4 haze(vec3 p, vec3 eye, float time) {
	float dist = distance(p, eye);
	float open_sky = daylight(p);
	if (open_sky < 0.02) {
		return vec4(mix(vec3(0.010, 0.010, 0.026), vec3(0.006, 0.026, 0.032), smoothstep(6.0, 22.0, p.y - GATE.y)), 1.0 - exp(-dist * 0.016));
	}
	float amount = 1.0 - exp(-max(dist - 80.0, 0.0) * 0.00100);
	vec3 tint = mix(paint(vec3(0.17, 0.25, 0.29)), paint(vec3(0.20, 0.18, 0.35)), smoothstep(120.0, 400.0, dist));
	// Past the castle the air itself turns pale, which is what lifts the towers off the peaks.
	tint = mix(tint, paint(vec3(0.40, 0.355, 0.50)), smoothstep(640.0, 1050.0, dist));
	amount = max(amount, 0.68 * smoothstep(620.0, 1100.0, dist));

	vec2 out_from_crag = p.xz - CASTLE_XZ;
	float r = length(out_from_crag);
	float roll = sin(out_from_crag.x * 0.021 + time * 0.045) * 9.0
			+ sin(out_from_crag.y * 0.027 - time * 0.03 + out_from_crag.x * 0.011) * 7.0
			+ (brush - 0.5) * 22.0;
	float top = 44.0 + roll;
	float ring = smoothstep(112.0, 160.0, r) * (1.0 - smoothstep(330.0, 520.0, r));
	ring *= 1.0 - smoothstep(196.0, 236.0, p.z + roll * 0.6); // leave the farmland clear
	float mist = ring * (1.0 - smoothstep(top - 30.0, top + 16.0, p.y));
	mist *= smoothstep(130.0, 330.0, dist) * 0.9;
	// A second, thinner bank drifts across the far mountains.
	float bank_y = 128.0 + sin(p.x * 0.008 + time * 0.02) * 26.0 + sin(p.x * 0.023 - time * 0.03) * 11.0 + (brush - 0.5) * 40.0;
	float bank = smoothstep(600.0, 860.0, dist) * smoothstep(bank_y - 75.0, bank_y - 18.0, p.y) * (1.0 - smoothstep(bank_y, bank_y + 34.0, p.y));
	mist = max(mist, bank * 0.62);
	vec3 mist_tint = mix(paint(vec3(0.33, 0.29, 0.45)), paint(vec3(0.50, 0.42, 0.56)),
			clamp((p.y - mix(top, bank_y, step(mist, bank * 0.62 + 0.001)) + 34.0) / 40.0, 0.0, 1.0));

	return vec4(mix(tint, mist_tint, mist / max(mist + amount * (1.0 - mist), 0.001)), amount + mist * (1.0 - amount));
}

// Keeps a fire from bleaching whatever is right beside it, which underground is nearly everything.
float soften(float strength) {
	return strength / (1.0 + 0.16 * strength);
}

// Half-lambert light cut into four flat steps, with the dabs roughening each step's edge.
vec3 painted_light(vec3 normal, vec3 light_dir, vec3 colour, float attenuation) {
	float facing = smoothstep(0.30, 1.0, dot(normal, light_dir) * 0.5 + 0.5);
	float stepped = floor(facing * 4.0 + brush * 0.95) / 4.0;
	return mix(facing, stepped, 0.75) * attenuation * colour / PI;
}
