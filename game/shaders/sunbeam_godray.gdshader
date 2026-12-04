shader_type spatial;
render_mode blend_add, depth_draw_never, cull_disabled, unshaded, skip_vertex_transform;

uniform vec4 ray_color : source_color = vec4(1.0, 0.89, 0.56, 1.0);
uniform float intensity : hint_range(0.0, 2.0) = 0.16;
uniform float soft_scroll_speed : hint_range(0.0, 1.0) = 0.045;
uniform float fresnel_power : hint_range(0.5, 8.0) = 2.4;
uniform float stripe_frequency : hint_range(1.0, 24.0) = 5.0;

varying float axis_view_fade;

void vertex() {
	vec3 beam_center = MODEL_MATRIX[3].xyz;
	vec3 beam_axis = normalize(MODEL_MATRIX[1].xyz);
	float sx = length(MODEL_MATRIX[0].xyz);
	float sy = length(MODEL_MATRIX[1].xyz);

	vec3 cam_pos = INV_VIEW_MATRIX[3].xyz;
	vec3 to_cam = cam_pos - beam_center;
	float cam_len = max(length(to_cam), 0.001);
	vec3 view_dir = to_cam / cam_len;

	// Axial billboard around the tilted sunbeam axis so there are zero cone seams from any angle
	vec3 right = cross(beam_axis, view_dir);
	float r_len = length(right);
	right = r_len > 0.001 ? (right / r_len) : normalize(MODEL_MATRIX[0].xyz);

	// Gently fade when camera aligns head-on with the shaft axis
	axis_view_fade = smoothstep(0.95, 0.55, abs(dot(beam_axis, view_dir)));

	vec3 world_p = beam_center + right * (VERTEX.x * sx) + beam_axis * (VERTEX.y * sy);
	VERTEX = (VIEW_MATRIX * vec4(world_p, 1.0)).xyz;
	NORMAL = normalize((VIEW_MATRIX * vec4(view_dir, 0.0)).xyz);
}

void fragment() {
	// Silky bell-curve width fade to exact 0.0 at left & right quad edges
	float x_norm = clamp(abs(UV.x - 0.5) * 2.0, 0.0, 1.0);
	float width_fade = pow(clamp(1.0 - x_norm * x_norm, 0.0, 1.0), fresnel_power);

	// Smooth vertical dissolve at top and bottom
	float top_fade = smoothstep(0.0, 0.36, UV.y);
	float bot_fade = smoothstep(1.0, 0.54, UV.y);
	float vertical_fade = top_fade * bot_fade;

	// Subtle drifting godray ribbons
	float t = TIME * soft_scroll_speed;
	float s1 = 0.5 + 0.5 * sin(UV.x * TAU * stripe_frequency + t * 1.6);
	float s2 = 0.5 + 0.5 * sin(UV.x * TAU * (stripe_frequency * 0.5) - t * 1.1 + UV.y * 1.8);
	float shimmer = mix(0.55, 1.0, s1 * 0.58 + s2 * 0.42);

	// Soft camera proximity fade
	float cam_dist = length(VERTEX);
	float near_fade = smoothstep(3.5, 10.5, cam_dist);

	float alpha_out = clamp(
		intensity * width_fade * vertical_fade * shimmer * near_fade * axis_view_fade,
		0.0,
		0.24
	);
	ALBEDO = ray_color.rgb;
	ALPHA = alpha_out;
}
