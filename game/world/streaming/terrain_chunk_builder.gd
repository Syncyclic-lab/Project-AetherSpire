class_name TerrainChunkBuilder
extends StaticBody3D

@export var chunk_size: float = 64.0
@export_range(4, 64) var grid_resolution: int = 24
@export var height_scale: float = 4.5
@export var flat_center_radius: float = 16.0
@export var noise_seed: int = 101
@export var noise_frequency: float = 0.045
@export var terrain_color: Color = Color(0.32, 0.44, 0.36, 1.0)
@export var shadow_tint: Color = Color(0.16, 0.16, 0.36, 1.0)
@export var rim_color: Color = Color(0.58, 0.78, 0.98, 1.0)
@export var base_y_offset: float = -0.05

var mesh_instance: MeshInstance3D = null
var collision_shape: CollisionShape3D = null


func _ready() -> void:
	collision_layer = 129 # WorldStatic (1) + CameraBlock (128)
	collision_mask = 0
	rebuild_terrain()


func rebuild_terrain() -> void:
	var verts_per_side: int = maxi(grid_resolution, 4) + 1
	var step: float = chunk_size / float(verts_per_side - 1)
	var half: float = chunk_size * 0.5

	var noise: FastNoiseLite = FastNoiseLite.new()
	noise.seed = noise_seed
	noise.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
	noise.frequency = noise_frequency

	var heights: PackedFloat32Array = PackedFloat32Array()
	heights.resize(verts_per_side * verts_per_side)

	for gz: int in range(verts_per_side):
		var world_z: float = -half + float(gz) * step
		for gx: int in range(verts_per_side):
			var world_x: float = -half + float(gx) * step
			var radial: float = Vector2(world_x, world_z).length()
			var blend: float = clampf((radial - flat_center_radius) / maxf(half - flat_center_radius, 1.0), 0.0, 1.0)
			blend = blend * blend * (3.0 - 2.0 * blend)
			var n: float = (noise.get_noise_2d(world_x, world_z) + 1.0) * 0.5
			var h: float = base_y_offset + blend * (n * height_scale)
			heights[gz * verts_per_side + gx] = h

	_build_visual_mesh(verts_per_side, step, half, heights)
	_build_heightmap_collision(verts_per_side, step, heights)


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
			var p00: Vector3 = Vector3(-half + float(gx) * step, heights[gz * verts_per_side + gx], -half + float(gz) * step)
			var p10: Vector3 = Vector3(-half + float(gx + 1) * step, heights[gz * verts_per_side + (gx + 1)], -half + float(gz) * step)
			var p01: Vector3 = Vector3(-half + float(gx) * step, heights[(gz + 1) * verts_per_side + gx], -half + float(gz + 1) * step)
			var p11: Vector3 = Vector3(-half + float(gx + 1) * step, heights[(gz + 1) * verts_per_side + (gx + 1)], -half + float(gz + 1) * step)

			var uv00: Vector2 = Vector2(float(gx) / float(verts_per_side - 1), float(gz) / float(verts_per_side - 1))
			var uv10: Vector2 = Vector2(float(gx + 1) / float(verts_per_side - 1), float(gz) / float(verts_per_side - 1))
			var uv01: Vector2 = Vector2(float(gx) / float(verts_per_side - 1), float(gz + 1) / float(verts_per_side - 1))
			var uv11: Vector2 = Vector2(float(gx + 1) / float(verts_per_side - 1), float(gz + 1) / float(verts_per_side - 1))

			# Triangle 1
			st.set_uv(uv00)
			st.add_vertex(p00)
			st.set_uv(uv10)
			st.add_vertex(p10)
			st.set_uv(uv11)
			st.add_vertex(p11)

			# Triangle 2
			st.set_uv(uv00)
			st.add_vertex(p00)
			st.set_uv(uv11)
			st.add_vertex(p11)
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
	var shader: Shader = load("res://shaders/stylized_pbr.gdshader") as Shader
	if shader != null:
		var smat: ShaderMaterial = ShaderMaterial.new()
		smat.shader = shader
		smat.set_shader_parameter(&"albedo_color", terrain_color)
		smat.set_shader_parameter(&"shadow_tint", shadow_tint)
		smat.set_shader_parameter(&"rim_color", rim_color)
		smat.set_shader_parameter(&"roughness_val", 0.82)
		smat.set_shader_parameter(&"rim_strength", 0.35)
		smat.set_shader_parameter(&"brush_scale", 10.0)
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
