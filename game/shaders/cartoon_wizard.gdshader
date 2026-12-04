shader_type spatial;
render_mode cull_back, depth_draw_opaque;

uniform vec4 albedo_color : source_color = vec4(0.55, 0.35, 0.78, 1.0);
uniform vec4 shadow_tint : source_color = vec4(0.28, 0.19, 0.44, 1.0);
uniform vec4 rim_color : source_color = vec4(1.0, 0.86, 0.58, 1.0);
uniform vec4 emission_color : source_color = vec4(0.0, 0.0, 0.0, 1.0);
uniform float emission_strength : hint_range(0.0, 4.0) = 0.0;
uniform float roughness_val : hint_range(0.05, 1.0) = 0.52;
uniform float rim_power : hint_range(1.5, 6.0) = 3.0;
uniform float rim_strength : hint_range(0.0, 1.8) = 0.45;
uniform bool use_texture = false;
uniform sampler2D albedo_tex : source_color, repeat_enable;
uniform float tex_scale : hint_range(0.05, 4.0) = 1.0;
uniform bool use_triplanar = true;
uniform bool use_normal_map = false;
uniform sampler2D normal_tex : hint_normal, repeat_enable;
uniform float normal_strength : hint_range(0.0, 2.0) = 0.85;
uniform bool use_vertex_ao = false;

varying vec3 world_pos;
varying vec3 world_norm;

vec3 sample_triplanar(sampler2D tex, vec3 pos, vec3 norm, float scale) {
	vec3 weights = abs(norm);
	weights = pow(weights, vec3(4.0));
	weights /= max(weights.x + weights.y + weights.z, 0.0001);
	vec3 tx = texture(tex, pos.zy * scale).rgb;
	vec3 ty = texture(tex, pos.xz * scale).rgb;
	vec3 tz = texture(tex, pos.xy * scale).rgb;
	return tx * weights.x + ty * weights.y + tz * weights.z;
}

void vertex() {
	world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	world_norm = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
}

void fragment() {
	vec3 base_col = albedo_color.rgb;
	if (use_texture) {
		vec3 tex_col = use_triplanar
			? sample_triplanar(albedo_tex, world_pos, world_norm, tex_scale)
			: texture(albedo_tex, UV * tex_scale).rgb;
		base_col *= tex_col * 0.98;
	}
	if (use_vertex_ao) {
		vec3 ao_tint = mix(vec3(0.54, 0.46, 0.68), vec3(1.06, 1.04, 1.02), COLOR.rgb);
		base_col *= ao_tint;
	}

	ALBEDO = base_col;
	ROUGHNESS = roughness_val;

	if (use_normal_map) {
		NORMAL_MAP = texture(normal_tex, UV * tex_scale).rgb;
		NORMAL_MAP_DEPTH = normal_strength;
	}

	float fresnel = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), rim_power);
	vec3 rim_glow = rim_color.rgb * fresnel * rim_strength;
	EMISSION = emission_color.rgb * min(emission_strength, 3.2) + rim_glow * 0.18;
}

void light() {
	float ndl = dot(NORMAL, LIGHT);
	// 3-band modern cartoon cel ramp (deep violet shadow -> warm midtone -> bright key highlight)
	float band1 = smoothstep(-0.12, 0.06, ndl) * 0.58;
	float band2 = smoothstep(0.32, 0.44, ndl) * 0.28;
	float band3 = smoothstep(0.72, 0.80, ndl) * 0.14;
	float cel = clamp(band1 + band2 + band3, 0.0, 1.0);
	vec3 lit_tint = mix(shadow_tint.rgb, vec3(0.96, 0.94, 0.92), cel);
	DIFFUSE_LIGHT += ALBEDO * LIGHT_COLOR * ATTENUATION * lit_tint * 0.78;

	vec3 half_vec = normalize(LIGHT + VIEW);
	float spec = pow(max(dot(NORMAL, half_vec), 0.0), mix(52.0, 10.0, roughness_val));
	float toon_spec = smoothstep(0.42, 0.48, spec) * (1.0 - roughness_val * 0.72);
	SPECULAR_LIGHT += LIGHT_COLOR * ATTENUATION * toon_spec * 0.28;
}
