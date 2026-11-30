shader_type spatial;
render_mode blend_add, cull_disabled, unshaded, depth_draw_never;

uniform float scroll_speed : hint_range(0.1, 4.0) = 0.65;
uniform float hdr_boost : hint_range(1.0, 3.5) = 2.4;

vec3 rainbow_palette(float t) {
	vec3 a = vec3(0.55, 0.52, 0.72);
	vec3 b = vec3(0.45, 0.42, 0.28);
	vec3 c = vec3(1.0, 1.0, 1.0);
	vec3 d = vec3(0.05, 0.33, 0.67);
	return a + b * cos(6.28318 * (c * t + d));
}

void fragment() {
	float edge = smoothstep(0.0, 0.18, UV.y) * smoothstep(1.0, 0.82, UV.y);
	float rail = smoothstep(0.08, 0.01, abs(UV.y - 0.08)) + smoothstep(0.08, 0.01, abs(UV.y - 0.92));
	float runes = smoothstep(0.25, 0.9, sin(UV.x * 48.0 - TIME * scroll_speed * 4.0));
	float shimmer = 0.55 + 0.45 * sin(UV.x * 16.0 + TIME * scroll_speed * 2.5);

	vec3 col = rainbow_palette(UV.x * 1.4 - TIME * scroll_speed * 0.25);
	float alpha = clamp((edge * (0.38 + runes * 0.35 * shimmer) + rail * 0.75), 0.0, 1.0);
	ALBEDO = col * hdr_boost;
	ALPHA = alpha * 0.82;
}
