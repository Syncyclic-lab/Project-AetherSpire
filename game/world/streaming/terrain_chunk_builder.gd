class_name TerrainChunkBuilder
extends StaticBody3D

@export var chunk_size: float = 64.0
@export_range(4, 64) var grid_resolution: int = 32
@export var height_scale: float = 5.2
@export var flat_center_radius: float = 16.0
@export var noise_seed: int = 101
@export var noise_frequency: float = 0.042
@export var terrain_color: Color = Color(0.56, 0.62, 0.44, 1.0)
@export var shadow_tint: Color = Color(0.28, 0.24, 0.27, 1.0)
@export var rim_color: Color = Color(0.76, 0.82, 0.88, 1.0)
@export var base_y_offset: float = -0.05

var mesh_instance: MeshInstance3D = null
var collision_shape: CollisionShape3D = null


func _ready() -> void:
	collision_layer = 129 # WorldStatic (1) + CameraBlock (128)
	collision_mask = 0
	rebuild_terrain()


func rebuild_terrain() -> void:
	var res: int = maxi(grid_resolution, 24)
	var verts_per_side: int = res + 1
	var step: float = chunk_size / float(verts_per_side - 1)
	var half: float = chunk_size * 0.5

	var primary_noise: FastNoiseLite = FastNoiseLite.new()
	primary_noise.seed = noise_seed
	primary_noise.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
	primary_noise.frequency = noise_frequency
	primary_noise.fractal_type = FastNoiseLite.FRACTAL_FBM
	primary_noise.fractal_octaves = 3
	primary_noise.fractal_gain = 0.48

	var ridge_noise: FastNoiseLite = FastNoiseLite.new()
	ridge_noise.seed = noise_seed + 73
	ridge_noise.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
	ridge_noise.frequency = noise_frequency * 1.9

	var heights: PackedFloat32Array = PackedFloat32Array()
	heights.resize(verts_per_side * verts_per_side)

	var max_h: float = maxf(height_scale, 3.0)
	for gz: int in range(verts_per_side):
		var world_z: float = -half + float(gz) * step
		for gx: int in range(verts_per_side):
			var world_x: float = -half + float(gx) * step
			var radial: float = Vector2(world_x, world_z).length()
			var blend: float = clampf((radial - flat_center_radius) / maxf(half - flat_center_radius, 1.0), 0.0, 1.0)
			blend = blend * blend * (3.0 - 2.0 * blend)

			var n_main: float = (primary_noise.get_noise_2d(world_x, world_z) + 1.0) * 0.5
			var n_ridge: float = 1.0 - absf(ridge_noise.get_noise_2d(world_x, world_z))
			var outer_bluff: float = pow(clampf((radial - half * 0.68) / maxf(half * 0.34, 1.0), 0.0, 1.0), 1.6) * 2.4
			var h: float = base_y_offset + blend * ((n_main * 0.72 + n_ridge * 0.28) * max_h + outer_bluff)
			heights[gz * verts_per_side + gx] = h

	_build_visual_mesh(verts_per_side, step, half, heights)
	_build_heightmap_collision(verts_per_side, step, heights)


func _compute_vertex_biome_color(world_x: float, world_z: float, h: float) -> Color:
	var radial: float = Vector2(world_x, world_z).length()
	var plaza_mix: float = 1.0 - clampf((radial - (flat_center_radius - 3.5)) / 7.5, 0.0, 1.0)
	plaza_mix = plaza_mix * plaza_mix * (3.0 - 2.0 * plaza_mix)

	var ridge_mix: float = clampf((h - 1.65) / maxf(height_scale * 0.75, 1.5), 0.0, 1.0)

	# Warm cobblestone/parchment plaza center -> mossy sage meadow -> warm slate-ochre rock ridges
	var plaza_col: Color = Color(0.84, 0.79, 0.70, 1.0).lerp(terrain_color.lightened(0.22), 0.35)
	var meadow_col: Color = Color(0.46, 0.56, 0.39, 1.0).lerp(terrain_color.lightened(0.14), 0.55)
	var ridge_col: Color = Color(0.54, 0.49, 0.44, 1.0).lerp(terrain_color.darkened(0.12), 0.30)

	var slope_col: Color = meadow_col.lerp(ridge_col, ridge_mix)
	var out_col: Color = slope_col.lerp(plaza_col, plaza_mix)
	out_col.a = clampf(plaza_mix * 0.92 + 0.08, 0.08, 1.0)
	return out_col


func _build_visual_mesh(
	verts_per_side: int,
	step: float,
	half: float,
	heights: PackedFloat32Array
) -> void:
	var st: SurfaceTool = SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)

	for gz: int in range(verts_per_side - 1):
		for gx: int in range(verts_per_side - 1):
			var x0: float = -half + float(gx) * step
			var x1: float = -half + float(gx + 1) * step
			var z0: float = -half + float(gz) * step
			var z1: float = -half + float(gz + 1) * step

			var h00: float = heights[gz * verts_per_side + gx]
			var h10: float = heights[gz * verts_per_side + (gx + 1)]
			var h01: float = heights[(gz + 1) * verts_per_side + gx]
			var h11: float = heights[(gz + 1) * verts_per_side + (gx + 1)]

			var p00: Vector3 = Vector3(x0, h00, z0)
			var p10: Vector3 = Vector3(x1, h10, z0)
			var p01: Vector3 = Vector3(x0, h01, z1)
			var p11: Vector3 = Vector3(x1, h11, z1)

			var c00: Color = _compute_vertex_biome_color(x0, z0, h00)
			var c10: Color = _compute_vertex_biome_color(x1, z0, h10)
			var c01: Color = _compute_vertex_biome_color(x0, z1, h01)
			var c11: Color = _compute_vertex_biome_color(x1, z1, h11)

			var uv00: Vector2 = Vector2(float(gx) / float(verts_per_side - 1), float(gz) / float(verts_per_side - 1))
			var uv10: Vector2 = Vector2(float(gx + 1) / float(verts_per_side - 1), float(gz) / float(verts_per_side - 1))
			var uv01: Vector2 = Vector2(float(gx) / float(verts_per_side - 1), float(gz + 1) / float(verts_per_side - 1))
			var uv11: Vector2 = Vector2(float(gx + 1) / float(verts_per_side - 1), float(gz + 1) / float(verts_per_side - 1))

			# Triangle 1
			st.set_color(c00)
			st.set_uv(uv00)
			st.add_vertex(p00)
			st.set_color(c10)
			st.set_uv(uv10)
			st.add_vertex(p10)
			st.set_color(c11)
			st.set_uv(uv11)
			st.add_vertex(p11)

			# Triangle 2
			st.set_color(c00)
			st.set_uv(uv00)
			st.add_vertex(p00)
			st.set_color(c11)
			st.set_uv(uv11)
			st.add_vertex(p11)
			st.set_color(c01)
			st.set_uv(uv01)
			st.add_vertex(p01)

	st.generate_normals()
	var arr_mesh: ArrayMesh = st.commit()

	if mesh_instance == null:
		mesh_instance = get_node_or_null("TerrainMesh") as MeshInstance3D
	if mesh_instance == null:
		mesh_instance = MeshInstance3D.new()
		mesh_instance.name = "TerrainMesh"
		add_child(mesh_instance)

	mesh_instance.mesh = arr_mesh
	var shader: Shader = load("res://shaders/inked_storybook.gdshader") as Shader
	if shader != null:
		var smat: ShaderMaterial = ShaderMaterial.new()
		smat.shader = shader
		smat.set_shader_parameter(&"albedo_color", Color(0.96, 0.94, 0.90, 1.0))
		smat.set_shader_parameter(&"shadow_color", Color(0.30, 0.25, 0.28, 1.0))
		smat.set_shader_parameter(&"ink_color", Color(0.12, 0.09, 0.09, 1.0))
		smat.set_shader_parameter(&"roughness_val", 0.90)
		smat.set_shader_parameter(&"hatch_density", 0.36)
		smat.set_shader_parameter(&"hatch_strength", 0.34)
		smat.set_shader_parameter(&"paper_grain_strength", 0.05)
		smat.set_shader_parameter(&"use_vertex_ao", false)
		smat.set_shader_parameter(&"use_vertex_color", true)
		var cobble_tex: Texture2D = load("res://assets/prototypes/textures_v4/gouache_cobble_storybook.png") as Texture2D
		if cobble_tex != null:
			smat.set_shader_parameter(&"use_texture", true)
			smat.set_shader_parameter(&"albedo_tex", cobble_tex)
			smat.set_shader_parameter(&"use_triplanar", true)
			smat.set_shader_parameter(&"tex_scale", 0.32)
		mesh_instance.material_override = smat


func _build_heightmap_collision(
	verts_per_side: int,
	step: float,
	heights: PackedFloat32Array
) -> void:
	var shape: HeightMapShape3D = HeightMapShape3D.new()
	shape.map_width = verts_per_side
	shape.map_depth = verts_per_side
	shape.map_data = heights

	if collision_shape == null:
		collision_shape = get_node_or_null("TerrainCollision") as CollisionShape3D
	if collision_shape == null:
		collision_shape = CollisionShape3D.new()
		collision_shape.name = "TerrainCollision"
		add_child(collision_shape)

	collision_shape.shape = shape
	collision_shape.scale = Vector3(step, 1.0, step)
