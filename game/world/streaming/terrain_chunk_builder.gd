class_name TerrainChunkBuilder
extends StaticBody3D

@export var chunk_size: float = 64.0
@export_range(4, 64) var grid_resolution: int = 32
@export var height_scale: float = 5.4
@export var flat_center_radius: float = 16.0
@export var noise_seed: int = 101
@export var noise_frequency: float = 0.042
@export var terrain_color: Color = Color(0.56, 0.62, 0.44, 1.0)
@export var shadow_tint: Color = Color(0.28, 0.24, 0.28, 1.0)
@export var rim_color: Color = Color(0.76, 0.82, 0.88, 1.0)
@export var base_y_offset: float = -0.05

var mesh_instance: MeshInstance3D = null
var collision_shape: CollisionShape3D = null
var perimeter_boundary: StaticBody3D = null

var _heights: PackedFloat32Array = PackedFloat32Array()
var _verts_per_side: int = 0
var _step: float = 1.0
var _half: float = 32.0


func _ready() -> void:
	collision_layer = 129 # WorldStatic (1) + CameraBlock (128)
	collision_mask = 0
	rebuild_terrain()


func get_height_at(world_x: float, world_z: float) -> float:
	if _heights.is_empty() or _verts_per_side < 2:
		return base_y_offset
	var fx: float = clampf((world_x + _half) / _step, 0.0, float(_verts_per_side - 1))
	var fz: float = clampf((world_z + _half) / _step, 0.0, float(_verts_per_side - 1))
	var x0: int = mini(int(floor(fx)), _verts_per_side - 2)
	var z0: int = mini(int(floor(fz)), _verts_per_side - 2)
	var tx: float = fx - float(x0)
	var tz: float = fz - float(z0)
	var h00: float = _heights[z0 * _verts_per_side + x0]
	var h10: float = _heights[z0 * _verts_per_side + (x0 + 1)]
	var h01: float = _heights[(z0 + 1) * _verts_per_side + x0]
	var h11: float = _heights[(z0 + 1) * _verts_per_side + (x0 + 1)]
	return lerpf(lerpf(h00, h10, tx), lerpf(h01, h11, tx), tz)


func rebuild_terrain() -> void:
	var res: int = maxi(grid_resolution, 24)
	_verts_per_side = res + 1
	_step = chunk_size / float(_verts_per_side - 1)
	_half = chunk_size * 0.5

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

	_heights = PackedFloat32Array()
	_heights.resize(_verts_per_side * _verts_per_side)

	var max_h: float = maxf(height_scale, 3.2)
	for gz: int in range(_verts_per_side):
		var world_z: float = -_half + float(gz) * _step
		for gx: int in range(_verts_per_side):
			var world_x: float = -_half + float(gx) * _step
			var radial: float = Vector2(world_x, world_z).length()
			var blend: float = clampf((radial - flat_center_radius) / maxf(_half - flat_center_radius, 1.0), 0.0, 1.0)
			blend = blend * blend * (3.0 - 2.0 * blend)

			var n_main: float = (primary_noise.get_noise_2d(world_x, world_z) + 1.0) * 0.5
			var n_ridge: float = 1.0 - absf(ridge_noise.get_noise_2d(world_x, world_z))
			# Natural canyon rim bluffs rising steeply around the outer edge so map feels enclosed
			var edge_dist: float = maxf(absf(world_x), absf(world_z))
			var rim_t: float = clampf((edge_dist - _half * 0.76) / maxf(_half * 0.24, 1.0), 0.0, 1.0)
			var canyon_bluff: float = rim_t * rim_t * (8.5 + n_main * 3.5)
			var h: float = base_y_offset + blend * ((n_main * 0.72 + n_ridge * 0.28) * max_h) + canyon_bluff
			_heights[gz * _verts_per_side + gx] = h

	_build_visual_mesh(_verts_per_side, _step, _half, _heights)
	_build_heightmap_collision(_verts_per_side, _step, _heights)
	_build_perimeter_boundary(_half)


func _compute_vertex_biome_color(world_x: float, world_z: float, h: float) -> Color:
	var radial: float = Vector2(world_x, world_z).length()
	var plaza_mix: float = 1.0 - clampf((radial - (flat_center_radius - 3.5)) / 7.0, 0.0, 1.0)
	plaza_mix = plaza_mix * plaza_mix * (3.0 - 2.0 * plaza_mix)

	var ridge_mix: float = clampf((h - 2.4) / maxf(height_scale * 1.1, 2.5), 0.0, 1.0)

	# Warm muted cobblestone plaza -> lush storybook sage meadow -> warm slate-ochre canyon bluffs
	var plaza_col: Color = Color(0.92, 0.89, 0.84, 1.0).lerp(terrain_color.lightened(0.32), 0.22)
	var meadow_col: Color = Color(0.84, 0.90, 0.78, 1.0).lerp(terrain_color.lightened(0.28), 0.35)
	var ridge_col: Color = Color(0.68, 0.64, 0.58, 1.0).lerp(terrain_color.darkened(0.06), 0.25)

	var slope_col: Color = meadow_col.lerp(ridge_col, ridge_mix)
	var out_col: Color = slope_col.lerp(plaza_col, plaza_mix)
	# Alpha channel blends albedo_tex (cobblestone plaza) vs albedo_tex_2 (meadow grass)
	out_col.a = clampf(plaza_mix, 0.0, 1.0)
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
		smat.set_shader_parameter(&"shadow_color", Color(0.30, 0.26, 0.32, 1.0))
		smat.set_shader_parameter(&"ink_color", Color(0.14, 0.11, 0.11, 1.0))
		smat.set_shader_parameter(&"roughness_val", 0.92)
		smat.set_shader_parameter(&"hatch_density", 0.44)
		smat.set_shader_parameter(&"hatch_strength", 0.24)
		smat.set_shader_parameter(&"paper_grain_strength", 0.04)
		smat.set_shader_parameter(&"rim_strength", 0.06)
		smat.set_shader_parameter(&"use_vertex_ao", false)
		smat.set_shader_parameter(&"use_vertex_color", true)
		var cobble_tex: Texture2D = load("res://assets/prototypes/textures_v4/gouache_cobble_storybook.png") as Texture2D
		var grass_tex: Texture2D = load("res://assets/prototypes/textures_v4/gouache_grass_meadow.png") as Texture2D
		if cobble_tex != null:
			smat.set_shader_parameter(&"use_texture", true)
			smat.set_shader_parameter(&"albedo_tex", cobble_tex)
			smat.set_shader_parameter(&"use_triplanar", true)
			smat.set_shader_parameter(&"tex_scale", 0.34)
		if grass_tex != null:
			smat.set_shader_parameter(&"use_secondary_texture", true)
			smat.set_shader_parameter(&"albedo_tex_2", grass_tex)
			smat.set_shader_parameter(&"tex_scale_2", 0.26)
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


func _build_perimeter_boundary(half: float) -> void:
	if perimeter_boundary == null:
		perimeter_boundary = get_node_or_null("PerimeterBoundary") as StaticBody3D
	if perimeter_boundary != null:
		for child: Node in perimeter_boundary.get_children():
			child.queue_free()
	else:
		perimeter_boundary = StaticBody3D.new()
		perimeter_boundary.name = "PerimeterBoundary"
		# Layer 1 (WorldStatic) ONLY — intentionally omits Layer 8 (CameraBlock) so camera never jerks
		perimeter_boundary.collision_layer = 1
		perimeter_boundary.collision_mask = 0
		add_child(perimeter_boundary)

	var playable_half: float = maxf(half - 3.5, 12.0)
	var span: float = playable_half * 2.0 + 4.0
	var wall_h: float = 28.0
	var wall_t: float = 2.5
	var specs: Array[Array] = [
		["NorthWall", Vector3(0.0, 10.0, -playable_half), Vector3(span, wall_h, wall_t)],
		["SouthWall", Vector3(0.0, 10.0, playable_half), Vector3(span, wall_h, wall_t)],
		["EastWall", Vector3(playable_half, 10.0, 0.0), Vector3(wall_t, wall_h, span)],
		["WestWall", Vector3(-playable_half, 10.0, 0.0), Vector3(wall_t, wall_h, span)],
	]
	for spec: Array in specs:
		var cs: CollisionShape3D = CollisionShape3D.new()
		cs.name = str(spec[0])
		var box: BoxShape3D = BoxShape3D.new()
		box.size = spec[2] as Vector3
		cs.shape = box
		cs.position = spec[1] as Vector3
		perimeter_boundary.add_child(cs)
