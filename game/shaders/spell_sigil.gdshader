shader_type spatial;
render_mode blend_add, cull_disabled, unshaded, depth_draw_never;

uniform vec4 school_color : source_color = vec4(0.71, 0.28, 1.0, 1.0);
uniform float hdr_boost : hint_range(1.0, 3.5) = 2.8;
uniform float spin_speed : hint_range(-4.0, 4.0) = 1.4;
uniform float fade_alpha : hint_range(0.0, 1.0) = 1.0;

mat2 rot2d(float a) {
	float c = cos(a);
	float s = sin(a);
	return mat2(vec2(c, -s), vec2(s, c));
}

void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	float r = length(p);
	if (r > 1.0) {
		discard;
	}

	vec2 p_outer = rot2d(TIME * spin_speed) * p;
	vec2 p_inner = rot2d(-TIME * spin_speed * 1.6) * p;
	float a_outer = atan(p_outer.y, p_outer.x);
	float a_inner = atan(p_inner.y, p_inner.x);

	// Concentric rings
	float ring1 = smoothstep(0.032, 0.008, abs(r - 0.88));
	float ring2 = smoothstep(0.025, 0.006, abs(r - 0.64));
	float ring3 = smoothstep(0.022, 0.006, abs(r - 0.34));

	// Outer rune tick marks
	float rune_ticks = smoothstep(0.4, 0.85, sin(a_outer * 18.0)) * smoothstep(0.09, 0.02, abs(r - 0.76));

	// Rotating 6-point inner star spokes
	float star_angle = mod(a_inner + 3.14159265, 1.04719755) - 0.52359877;
	float star_line = smoothstep(0.035, 0.008, abs(r * cos(star_angle) - 0.30)) * step(r, 0.64);

	float pattern = clamp(ring1 + ring2 * 0.9 + ring3 * 0.85 + rune_ticks * 0.9 + star_line * 0.85, 0.0, 1.0);
	float soft_core = exp(-r * 3.4) * 0.45;
	float edge_fade = smoothstep(1.0, 0.82, r);

	float intensity = (pattern + soft_core) * edge_fade * fade_alpha;
	vec3 final_col = mix(school_color.rgb, vec3(1.0, 0.96, 0.82), pattern * 0.35);
	ALBEDO = final_col * hdr_boost;
	ALPHA = clamp(intensity, 0.0, 1.0);
}
