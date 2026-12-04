shader_type spatial;
render_mode cull_back, depth_draw_opaque, unshaded;

uniform vec4 core_color : source_color = vec4(1.0, 0.94, 0.65, 1.0);
uniform vec4 mid_flame_color : source_color = vec4(1.0, 0.34, 0.03, 1.0);
uniform vec4 corona_color : source_color = vec4(0.78, 0.05, 0.01, 1.0);
uniform float scroll_speed : hint_range(0.5, 12.0) = 5.4;
uniform float hdr_boost : hint_range(1.0, 6.0) = 2.15;
uniform float flutter_amplitude : hint_range(0.0, 0.08) = 0.020;
uniform float fresnel_power : hint_range(0.8, 5.0) = 2.0;
uniform float dissolve_amount : hint_range(0.0, 1.0) = 0.0;

varying vec3 v_local_pos;

float hash21(vec2 p) {
	p = fract(p * vec2(127.1, 311.7));
	p += dot(p, p + 34.5);
	return fract(p.x * p.y);
}

float vnoise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	float a = hash21(i);
	float b = hash21(i + vec2(1.0, 0.0));
	float c = hash21(i + vec2(0.0, 1.0));
	float d = hash21(i + vec2(1.0, 1.0));
	return mix(mix(a, b, f.x), mix(c, d, f.x), f.y);
}

float fbm(vec2 p) {
	float v = 0.0;
	float amp = 0.5;
	for (int i = 0; i < 4; i++) {
		v += amp * vnoise(p);
		p = p * 2.12 + vec2(17.3, 9.1);
		amp *= 0.5;
	}
	return v;
}

void vertex() {
	float tail_weight = clamp((VERTEX.z + 0.34) * 1.35, 0.14, 1.0);
	float w1 = sin(VERTEX.z * 14.0 - TIME * 19.0 + VERTEX.x * 9.0);
	float w2 = cos(VERTEX.y * 12.0 + VERTEX.z * 18.0 - TIME * 24.0);
	float w3 = sin((VERTEX.x - VERTEX.y) * 16.0 - TIME * 15.0);
	float flutter = (w1 * 0.52 + w2 * 0.33 + w3 * 0.15) * flutter_amplitude * tail_weight;
	VERTEX += NORMAL * flutter;
	v_local_pos = VERTEX;
}

void fragment() {
	vec3 n = normalize(NORMAL);
	vec3 v = normalize(VIEW);
	float ndotv = clamp(dot(n, v), 0.0, 1.0);
	float fresnel = pow(1.0 - ndotv, fresnel_power);
	float core_mask = pow(ndotv, 1.55);

	// Dual seamless UV/3D scrolling magma & flame tongue octaves
	vec2 uv_a = vec2(v_local_pos.x * 4.6 + v_local_pos.y * 2.4, v_local_pos.z * 4.8 - TIME * scroll_speed);
	vec2 uv_b = vec2(v_local_pos.y * 5.2 - v_local_pos.x * 2.8, UV.y * 6.5 - TIME * scroll_speed * 1.38);

	float magma_a = fbm(uv_a);
	float magma_b = fbm(uv_b + vec2(magma_a * 1.35, -magma_a * 0.85));
	float flame_tongues = clamp(magma_a * 0.55 + magma_b * 0.65, 0.0, 1.0);

	// Dissolve threshold for exploding impact fireball
	if (dissolve_amount > 0.001) {
		float dissolve_field = flame_tongues * 0.78 + core_mask * 0.22;
		if (dissolve_field < dissolve_amount) {
			discard;
		}
	}

	// Nose-to-tail heat bias (nose at -Z runs hottest white-gold)
	float nose_heat = smoothstep(0.55, -0.30, v_local_pos.z);
	float heat = clamp(flame_tongues * 0.68 + core_mask * 0.55 + nose_heat * 0.35 - fresnel * 0.42, 0.0, 1.0);

	// Deep crimson corona -> molten orange -> blazing white-gold core
	vec3 col = mix(corona_color.rgb, mid_flame_color.rgb, smoothstep(0.12, 0.58, heat));
	col = mix(col, core_color.rgb, smoothstep(0.56, 0.92, heat));

	// Crackling Fresnel corona rim
	float corona_pulse = 0.65 + 0.65 * flame_tongues;
	col += corona_color.rgb * fresnel * 1.65 * corona_pulse;
	col += mid_flame_color.rgb * fresnel * flame_tongues * 0.95;

	// Dissolve glowing ember edge
	if (dissolve_amount > 0.001) {
		float edge = smoothstep(0.14, 0.0, (flame_tongues * 0.78 + core_mask * 0.22) - dissolve_amount);
		col += core_color.rgb * edge * 1.8;
	}

	ALBEDO = col * hdr_boost * (1.0 - dissolve_amount * 0.35);
}
