shader_type spatial;
render_mode cull_back, depth_draw_opaque;

uniform vec4 albedo_color : source_color = vec4(0.45, 0.35, 0.65, 1.0);
uniform vec4 shadow_tint : source_color = vec4(0.18, 0.16, 0.36, 1.0);
uniform vec4 rim_color : source_color = vec4(0.62, 0.78, 1.0, 1.0);
uniform vec4 emission_color : source_color = vec4(0.0, 0.0, 0.0, 1.0);
uniform float emission_strength : hint_range(0.0, 3.5) = 0.0;
uniform float roughness_val : hint_range(0.05, 1.0) = 0.55;
uniform float rim_power : hint_range(1.0, 8.0) = 3.2;
uniform float rim_strength : hint_range(0.0, 2.0) = 0.65;
uniform float brush_scale : hint_range(1.0, 32.0) = 6.0;
uniform float dissolve_amount : hint_range(0.0, 1.0) = 0.0;

varying vec3 world_pos;

float hash31(vec3 p) {
	p = fract(p * 0.1031);
	p += dot(p, p.yzx + 33.33);
	return fract((p.x + p.y) * p.z);
}

float value_noise(vec3 p) {
	vec3 i = floor(p);
	vec3 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	float n000 = hash31(i);
	float n100 = hash31(i + vec3(1.0, 0.0, 0.0));
	float n010 = hash31(i + vec3(0.0, 1.0, 0.0));
	float n110 = hash31(i + vec3(1.0, 1.0, 0.0));
	float n001 = hash31(i + vec3(0.0, 0.0, 1.0));
	float n101 = hash31(i + vec3(1.0, 0.0, 1.0));
	float n011 = hash31(i + vec3(0.0, 1.0, 1.0));
	float n111 = hash31(i + vec3(1.0, 1.0, 1.0));
	float nx00 = mix(n000, n100, f.x);
	float nx10 = mix(n010, n110, f.x);
	float nx01 = mix(n001, n101, f.x);
	float nx11 = mix(n011, n111, f.x);
	float nxy0 = mix(nx00, nx10, f.y);
	float nxy1 = mix(nx01, nx11, f.y);
	return mix(nxy0, nxy1, f.z);
}

void vertex() {
	world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	float brush = value_noise(world_pos * brush_scale);
	if (dissolve_amount > 0.001) {
		float cut = value_noise(world_pos * 9.0);
		if (cut < dissolve_amount) {
			discard;
		}
	}

	vec3 painterly = albedo_color.rgb * mix(0.86, 1.14, brush);
	ALBEDO = painterly;
	ROUGHNESS = roughness_val;

	float fresnel = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), rim_power);
	vec3 rim_glow = rim_color.rgb * fresnel * rim_strength;
	EMISSION = emission_color.rgb * min(emission_strength, 3.5) + rim_glow * 0.45;
}

void light() {
	float ndl = dot(NORMAL, LIGHT);
	float stepped = smoothstep(-0.08, 0.12, ndl) * 0.72 + smoothstep(0.45, 0.58, ndl) * 0.28;
	vec3 lit_tint = mix(shadow_tint.rgb, vec3(1.0), stepped);
	DIFFUSE_LIGHT += ALBEDO * LIGHT_COLOR * ATTENUATION * lit_tint * 0.9;

	vec3 half_vec = normalize(LIGHT + VIEW);
	float spec = pow(max(dot(NORMAL, half_vec), 0.0), mix(48.0, 8.0, roughness_val));
	float stepped_spec = smoothstep(0.32, 0.38, spec) * (1.0 - roughness_val * 0.65);
	SPECULAR_LIGHT += LIGHT_COLOR * ATTENUATION * stepped_spec * 0.45;
}
