class_name DistrictAmbianceDecorator
extends Node3D

const ASSET_TREE: String = "res://assets/environment/gnarled_fantasy_tree.glb"
const ASSET_MUSHROOM: String = "res://assets/environment/giant_glow_mushroom_cluster.glb"
const ASSET_CLIFF: String = "res://assets/environment/mossy_boulder_cliff.glb"
const ASSET_LAMP: String = "res://assets/environment/storybook_lamp_post.glb"
const ASSET_ISLAND: String = "res://assets/environment/floating_sky_island.glb"
const ASSET_WALL: String = "res://assets/environment/stone_garden_wall_arch.glb"
const ASSET_COTTAGE: String = "res://assets/prototypes/storybook_cottage_tower.glb"
const ASSET_ARCHWAY: String = "res://assets/prototypes/rune_archway_and_props_v2.glb"

var district_id: StringName = &"sunspire_academy"
var prop_count: int = 0
var _terrain: TerrainChunkBuilder = null
var _floating_islands: Array[Node3D] = []
var _island_base_y: Array[float] = []
var _island_phases: Array[float] = []
var _time: float = 0.0


static func decorate_district(district_root: Node3D, p_district_id: StringName) -> DistrictAmbianceDecorator:
	if district_root == null:
		return null
	var existing: DistrictAmbianceDecorator = district_root.get_node_or_null("DistrictAmbianceDecorator") as DistrictAmbianceDecorator
	if existing != null:
		return existing

	var decorator: DistrictAmbianceDecorator = DistrictAmbianceDecorator.new()
	decorator.name = "DistrictAmbianceDecorator"
	decorator.district_id = p_district_id
	district_root.add_child(decorator)
	decorator._build_ambiance(district_root)
	return decorator


func _process(delta: float) -> void:
	_time += delta
	for i: int in range(_floating_islands.size()):
		var isl: Node3D = _floating_islands[i]
		if is_instance_valid(isl):
			isl.position.y = _island_base_y[i] + sin(_time * 0.65 + _island_phases[i]) * 0.42
			isl.rotation.y += delta * 0.025


func _ground_y(x: float, z: float, sink: float = 0.12) -> float:
	if _terrain != null:
		return _terrain.get_height_at(x, z) - sink
	return -sink


func _build_ambiance(district_root: Node3D) -> void:
	_terrain = _find_terrain(district_root)
	_upgrade_legacy_district_meshes(district_root)
	_upgrade_local_environment(district_root)

	# Ensure fallback perimeter boundary when a district has no TerrainChunkBuilder
	if _terrain == null:
		_build_fallback_perimeter(21.0)

	var cfg: Dictionary = _get_biome_config(district_id)
	var rng: RandomNumberGenerator = RandomNumberGenerator.new()
	rng.seed = int(cfg["seed"])

	var env_tint: Color = cfg["prop_tint"] as Color
	var lamp_color: Color = cfg["lamp_color"] as Color

	# 1. Floating sky-islands in perimeter sky ring
	var island_count: int = int(cfg["islands"])
	for i: int in range(island_count):
		var angle: float = (float(i) / float(island_count)) * TAU + rng.randf_range(-0.22, 0.22)
		var radius: float = rng.randf_range(35.0, 48.0)
		var height: float = rng.randf_range(7.0, 19.5)
		var sc: float = rng.randf_range(1.15, 1.72)
		var isl: Node3D = _spawn_prop(ASSET_ISLAND, Vector3(cos(angle) * radius, height, sin(angle) * radius), rng.randf_range(0.0, TAU), sc, env_tint)
		if isl != null:
			_floating_islands.append(isl)
			_island_base_y.append(height)
			_island_phases.append(rng.randf_range(0.0, TAU))

	# 2. Perimeter mossy boulder cliffs seated flush on terrain with solid collision
	var cliff_count: int = int(cfg["cliffs"])
	for i: int in range(cliff_count):
		var angle: float = (float(i) / float(cliff_count)) * TAU + rng.randf_range(-0.18, 0.18)
		var radius: float = rng.randf_range(22.5, 29.5)
		var cx: float = cos(angle) * radius
		var cz: float = sin(angle) * radius
		var sc: float = rng.randf_range(1.15, 1.75)
		var cliff: Node3D = _spawn_prop(ASSET_CLIFF, Vector3(cx, _ground_y(cx, cz, 0.35), cz), rng.randf_range(0.0, TAU), sc, env_tint)
		if cliff != null:
			_add_box_collider(cliff, Vector3(4.8, 3.8, 3.6), Vector3(0.0, 1.7, 0.0))

	# 3. Crooked storybook cottages & spire towers with solid collision
	var cottage_angles: Array[float] = [-2.25, -0.78, 2.38]
	var cottage_count: int = mini(int(cfg["cottages"]), cottage_angles.size())
	for i: int in range(cottage_count):
		var a: float = cottage_angles[i]
		var r: float = 20.5 + float(i % 2) * 2.5
		var cx: float = cos(a) * r
		var cz: float = sin(a) * r
		var pos: Vector3 = Vector3(cx, _ground_y(cx, cz, 0.18), cz)
		var yaw: float = atan2(-pos.x, -pos.z) + rng.randf_range(-0.35, 0.35)
		var cot: Node3D = _spawn_prop(ASSET_COTTAGE, pos, yaw, rng.randf_range(0.95, 1.22), env_tint)
		if cot != null:
			_add_box_collider(cot, Vector3(5.4, 7.5, 5.4), Vector3(0.0, 3.6, 0.0))

	# 4. Carved rune archway landmark framing the north/scenic vista
	_spawn_prop(ASSET_ARCHWAY, Vector3(0.0, _ground_y(0.0, -17.5, 0.08), -17.5), 0.0, 1.15, env_tint)

	# 5. Stone garden walls with solid collision
	var wall_count: int = int(cfg["walls"])
	for i: int in range(wall_count):
		var a: float = -PI * 0.85 + float(i) * (TAU / float(maxi(wall_count, 1)))
		var r: float = 16.5 + rng.randf_range(-1.2, 2.0)
		var wx: float = cos(a) * r
		var wz: float = sin(a) * r
		var pos: Vector3 = Vector3(wx, _ground_y(wx, wz, 0.12), wz)
		var yaw: float = atan2(-pos.x, -pos.z) + PI * 0.5
		var wall: Node3D = _spawn_prop(ASSET_WALL, pos, yaw, rng.randf_range(0.95, 1.15), env_tint)
		if wall != null:
			_add_box_collider(wall, Vector3(6.2, 1.6, 0.9), Vector3(0.0, 0.8, 0.0))

	# 6. Gnarled fantasy trees with solid trunk colliders
	var tree_count: int = int(cfg["trees"])
	for i: int in range(tree_count):
		var a: float = (float(i) / float(maxi(tree_count, 1))) * TAU + 0.31 + rng.randf_range(-0.15, 0.15)
		var r: float = rng.randf_range(15.5, 24.5)
		var tx: float = cos(a) * r
		var tz: float = sin(a) * r
		var sc: float = rng.randf_range(0.95, 1.45)
		var tree: Node3D = _spawn_prop(ASSET_TREE, Vector3(tx, _ground_y(tx, tz, 0.20), tz), rng.randf_range(0.0, TAU), sc, env_tint)
		if tree != null:
			_add_cylinder_collider(tree, 0.62, 4.2, Vector3(0.0, 2.0, 0.0))

	# 7. Giant glowing mushroom clusters
	var mush_count: int = int(cfg["mushrooms"])
	for i: int in range(mush_count):
		var a: float = (float(i) / float(maxi(mush_count, 1))) * TAU + 0.55 + rng.randf_range(-0.22, 0.22)
		var r: float = rng.randf_range(13.0, 21.5)
		var mx: float = cos(a) * r
		var mz: float = sin(a) * r
		var sc: float = rng.randf_range(0.85, 1.35)
		var mush: Node3D = _spawn_prop(ASSET_MUSHROOM, Vector3(mx, _ground_y(mx, mz, 0.15), mz), rng.randf_range(0.0, TAU), sc, env_tint)
		if mush != null:
			_add_cylinder_collider(mush, 0.55, 2.8, Vector3(0.0, 1.4, 0.0))

	# 8. Storybook lamp posts with warm OmniLight3D pools
	var lamp_count: int = int(cfg["lamps"])
	for i: int in range(lamp_count):
		var a: float = (float(i) / float(maxi(lamp_count, 1))) * TAU + 0.22
		var r: float = rng.randf_range(11.5, 15.0)
		var lx: float = cos(a) * r
		var lz: float = sin(a) * r
		var pos: Vector3 = Vector3(lx, _ground_y(lx, lz, 0.06), lz)
		var yaw: float = atan2(-pos.x, -pos.z)
		var lamp: Node3D = _spawn_prop(ASSET_LAMP, pos, yaw, 1.05, Color.WHITE)
		if lamp != null:
			_add_cylinder_collider(lamp, 0.30, 3.6, Vector3(0.0, 1.8, 0.0))
			var light: OmniLight3D = OmniLight3D.new()
			light.name = "LanternGlow"
			light.position = Vector3(0.0, 3.1, 0.0)
			light.light_color = lamp_color
			light.light_energy = 1.45
			light.omni_range = 8.5
			light.omni_attenuation = 1.6
			light.shadow_enabled = false
			lamp.add_child(light)

	# 9. Biome-specific drifting ambient particles
	_spawn_ambient_particles(cfg)

	if district_id == &"sunspire_academy":
		SunspireAlphaStage.enhance_sunspire(district_root)


func _find_terrain(node: Node) -> TerrainChunkBuilder:
	if node is TerrainChunkBuilder:
		return node as TerrainChunkBuilder
	for child: Node in node.get_children():
		var found: TerrainChunkBuilder = _find_terrain(child)
		if found != null:
			return found
	return null


func _add_box_collider(parent: Node3D, size: Vector3, offset: Vector3) -> void:
	var body: StaticBody3D = StaticBody3D.new()
	body.name = "PropCollider"
	body.collision_layer = 129 # WorldStatic (1) + CameraBlock (128)
	body.collision_mask = 0
	var cs: CollisionShape3D = CollisionShape3D.new()
	var box: BoxShape3D = BoxShape3D.new()
	box.size = size
	cs.shape = box
	cs.position = offset
	body.add_child(cs)
	parent.add_child(body)


func _add_cylinder_collider(parent: Node3D, radius: float, height: float, offset: Vector3) -> void:
	var body: StaticBody3D = StaticBody3D.new()
	body.name = "PropCollider"
	body.collision_layer = 1 # WorldStatic only for slender trunks/lamps so camera doesn't jitter
	body.collision_mask = 0
	var cs: CollisionShape3D = CollisionShape3D.new()
	var cyl: CylinderShape3D = CylinderShape3D.new()
	cyl.radius = radius
	cyl.height = height
	cs.shape = cyl
	cs.position = offset
	body.add_child(cs)
	parent.add_child(body)


func _build_fallback_perimeter(playable_half: float) -> void:
	var boundary: StaticBody3D = StaticBody3D.new()
	boundary.name = "PerimeterBoundary"
	boundary.collision_layer = 1 # WorldStatic only
	boundary.collision_mask = 0
	add_child(boundary)
	var span: float = playable_half * 2.0 + 4.0
	var specs: Array[Array] = [
		["NorthWall", Vector3(0.0, 10.0, -playable_half), Vector3(span, 24.0, 2.0)],
		["SouthWall", Vector3(0.0, 10.0, playable_half), Vector3(span, 24.0, 2.0)],
		["EastWall", Vector3(playable_half, 10.0, 0.0), Vector3(2.0, 24.0, span)],
		["WestWall", Vector3(-playable_half, 10.0, 0.0), Vector3(2.0, 24.0, span)],
	]
	for spec: Array in specs:
		var cs: CollisionShape3D = CollisionShape3D.new()
		cs.name = str(spec[0])
		var box: BoxShape3D = BoxShape3D.new()
		box.size = spec[2] as Vector3
		cs.shape = box
		cs.position = spec[1] as Vector3
		boundary.add_child(cs)


func _spawn_prop(
	asset_path: String,
	pos: Vector3,
	yaw: float,
	uniform_scale: float,
	tint: Color
) -> Node3D:
	var packed: PackedScene = load(asset_path) as PackedScene
	if packed == null:
		return null
	var inst: Node3D = packed.instantiate() as Node3D
	if inst == null:
		return null
	inst.position = pos
	inst.rotation.y = yaw
	inst.scale = Vector3.ONE * uniform_scale
	add_child(inst)
	StorybookStyleLibrary.apply_inked_style(inst, false, tint)
	prop_count += 1
	return inst


func _spawn_ambient_particles(cfg: Dictionary) -> void:
	var particles: GPUParticles3D = GPUParticles3D.new()
	particles.name = "BiomeAmbientParticles"
	particles.position = Vector3(0.0, float(cfg["particle_height"]), 0.0)
	particles.amount = 96
	particles.lifetime = 6.5
	particles.preprocess = 3.0
	particles.visibility_aabb = AABB(Vector3(-32.0, -6.0, -32.0), Vector3(64.0, 20.0, 64.0))

	var pmat: ParticleProcessMaterial = ParticleProcessMaterial.new()
	pmat.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX
	pmat.emission_box_extents = Vector3(22.0, 4.5, 22.0)
	pmat.direction = cfg["particle_dir"] as Vector3
	pmat.spread = 35.0
	pmat.initial_velocity_min = 0.25
	pmat.initial_velocity_max = 0.75
	pmat.gravity = cfg["particle_gravity"] as Vector3
	pmat.scale_min = 0.07
	pmat.scale_max = 0.16
	particles.process_material = pmat

	var quad: QuadMesh = QuadMesh.new()
	quad.size = Vector2(0.18, 0.18)
	var qmat: StandardMaterial3D = StandardMaterial3D.new()
	qmat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	qmat.billboard_mode = BaseMaterial3D.BILLBOARD_ENABLED
	qmat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	var pcol: Color = cfg["particle_color"] as Color
	qmat.albedo_color = pcol
	qmat.emission_enabled = true
	qmat.emission = pcol
	qmat.emission_energy_multiplier = 1.65
	quad.material = qmat
	particles.draw_pass_1 = quad

	add_child(particles)


func _upgrade_local_environment(district_root: Node3D) -> void:
	var env_node: WorldEnvironment = district_root.get_node_or_null("WorldEnvironment") as WorldEnvironment
	if env_node == null or env_node.environment == null:
		return
	var env: Environment = env_node.environment
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	env.tonemap_exposure = 0.98
	env.glow_enabled = true
	env.glow_hdr_threshold = 1.75
	env.glow_intensity = 0.55
	env.glow_bloom = 0.14
	env.fog_enabled = true
	env.fog_light_color = Color(0.86, 0.85, 0.80, 1.0)
	env.fog_density = 0.0028
	env.ambient_light_color = Color(0.84, 0.82, 0.78, 1.0)
	env.ambient_light_energy = 0.74
	if env.sky != null and env.sky.sky_material is ProceduralSkyMaterial:
		var sky_mat: ProceduralSkyMaterial = env.sky.sky_material as ProceduralSkyMaterial
		sky_mat.sky_top_color = Color(0.20, 0.48, 0.84, 1.0)
		sky_mat.sky_horizon_color = Color(0.86, 0.87, 0.80, 1.0)
		sky_mat.ground_horizon_color = Color(0.58, 0.54, 0.46, 1.0)
		sky_mat.ground_bottom_color = Color(0.32, 0.34, 0.28, 1.0)


func _upgrade_legacy_district_meshes(district_root: Node3D) -> void:
	var inked_shader: Shader = load("res://shaders/inked_storybook.gdshader") as Shader
	var outline_shader: Shader = load("res://shaders/inked_outline.gdshader") as Shader
	var cobble_tex: Texture2D = load("res://assets/prototypes/textures_v4/gouache_cobble_storybook.png") as Texture2D
	var grass_tex: Texture2D = load("res://assets/prototypes/textures_v4/gouache_grass_meadow.png") as Texture2D
	var fabric_tex: Texture2D = load("res://assets/prototypes/textures_v4/gouache_fabric_crimson.png") as Texture2D
	var stone_tex: Texture2D = load("res://assets/prototypes/textures/carved_stone_albedo.png") as Texture2D
	if inked_shader == null:
		return

	var outline_mat: ShaderMaterial = null
	if outline_shader != null:
		outline_mat = ShaderMaterial.new()
		outline_mat.shader = outline_shader
		outline_mat.set_shader_parameter(&"outline_color", Color(0.12, 0.09, 0.09, 1.0))
		outline_mat.set_shader_parameter(&"outline_width", 0.012)
		outline_mat.set_shader_parameter(&"wobble_strength", 0.16)

	_upgrade_mesh_recursive(district_root, inked_shader, outline_mat, cobble_tex, grass_tex, fabric_tex, stone_tex)


func _upgrade_mesh_recursive(
	node: Node,
	inked_shader: Shader,
	outline_mat: ShaderMaterial,
	cobble_tex: Texture2D,
	grass_tex: Texture2D,
	fabric_tex: Texture2D,
	stone_tex: Texture2D
) -> void:
	if node == self:
		return
	if node.is_in_group(&"player") or node.is_in_group(&"enemy") or node.is_in_group(&"npc"):
		return
	if node is TerrainChunkBuilder:
		return

	if node is MeshInstance3D:
		var mi: MeshInstance3D = node as MeshInstance3D
		if mi.mesh != null and mi.material_override == null:
			var mat0: Material = mi.get_active_material(0)
			if mat0 is ShaderMaterial:
				var sm: ShaderMaterial = mat0 as ShaderMaterial
				if sm.shader != null and sm.shader.resource_path.ends_with("stylized_pbr.gdshader"):
					var old_col: Variant = sm.get_shader_parameter(&"albedo_color")
					var col: Color = old_col as Color if old_col is Color else Color(0.72, 0.68, 0.62, 1.0)
					var new_mat: ShaderMaterial = ShaderMaterial.new()
					new_mat.shader = inked_shader
					new_mat.set_shader_parameter(&"albedo_color", col.lightened(0.08))
					new_mat.set_shader_parameter(&"shadow_color", Color(0.28, 0.24, 0.30, 1.0))
					new_mat.set_shader_parameter(&"ink_color", Color(0.13, 0.10, 0.10, 1.0))
					new_mat.set_shader_parameter(&"roughness_val", 0.88)
					new_mat.set_shader_parameter(&"hatch_strength", 0.32)
					new_mat.set_shader_parameter(&"use_vertex_ao", false)
					var lname: String = (mi.name + "_" + (mi.get_parent().name if mi.get_parent() != null else "")).to_lower()
					var chosen_tex: Texture2D = stone_tex
					if lname.contains("vine") or lname.contains("bramble") or lname.contains("hedge"):
						chosen_tex = grass_tex
					elif lname.contains("stall") or lname.contains("awning"):
						chosen_tex = fabric_tex
					elif lname.contains("floor") or lname.contains("plaza") or lname.contains("ground"):
						chosen_tex = cobble_tex
					if chosen_tex != null:
						new_mat.set_shader_parameter(&"use_texture", true)
						new_mat.set_shader_parameter(&"albedo_tex", chosen_tex)
						new_mat.set_shader_parameter(&"use_triplanar", true)
						new_mat.set_shader_parameter(&"tex_scale", 0.38)
					if outline_mat != null and not lname.contains("floor"):
						new_mat.next_pass = outline_mat
					mi.material_override = new_mat

	for child: Node in node.get_children():
		_upgrade_mesh_recursive(child, inked_shader, outline_mat, cobble_tex, grass_tex, fabric_tex, stone_tex)


func _get_biome_config(id: StringName) -> Dictionary:
	match id:
		&"bramble_market":
			return {
				"seed": 2026,
				"islands": 6,
				"cliffs": 7,
				"cottages": 2,
				"walls": 4,
				"trees": 6,
				"mushrooms": 9,
				"lamps": 5,
				"prop_tint": Color(0.96, 1.0, 0.90, 1.0),
				"lamp_color": Color(1.0, 0.82, 0.48, 1.0),
				"particle_color": Color(0.76, 0.98, 0.56, 0.82),
				"particle_dir": Vector3(0.15, 0.45, 0.1),
				"particle_gravity": Vector3(0.0, 0.05, 0.0),
				"particle_height": 2.4,
			}
		&"clockwork_canal":
			return {
				"seed": 3037,
				"islands": 6,
				"cliffs": 6,
				"cottages": 3,
				"walls": 5,
				"trees": 4,
				"mushrooms": 3,
				"lamps": 6,
				"prop_tint": Color(0.94, 0.96, 0.98, 1.0),
				"lamp_color": Color(1.0, 0.78, 0.44, 1.0),
				"particle_color": Color(0.78, 0.88, 0.94, 0.55),
				"particle_dir": Vector3(0.35, 0.12, 0.0),
				"particle_gravity": Vector3(0.0, 0.02, 0.0),
				"particle_height": 1.8,
			}
		&"frostglass_terrace":
			return {
				"seed": 4048,
				"islands": 6,
				"cliffs": 9,
				"cottages": 2,
				"walls": 4,
				"trees": 5,
				"mushrooms": 4,
				"lamps": 5,
				"prop_tint": Color(0.84, 0.94, 1.0, 1.0),
				"lamp_color": Color(0.76, 0.92, 1.0, 1.0),
				"particle_color": Color(0.92, 0.96, 1.0, 0.85),
				"particle_dir": Vector3(0.2, -1.0, 0.1),
				"particle_gravity": Vector3(0.0, -0.35, 0.0),
				"particle_height": 8.0,
			}
		&"cinder_foundry":
			return {
				"seed": 5059,
				"islands": 6,
				"cliffs": 10,
				"cottages": 2,
				"walls": 4,
				"trees": 2,
				"mushrooms": 5,
				"lamps": 6,
				"prop_tint": Color(0.96, 0.82, 0.76, 1.0),
				"lamp_color": Color(1.0, 0.58, 0.26, 1.0),
				"particle_color": Color(1.0, 0.62, 0.24, 0.90),
				"particle_dir": Vector3(0.1, 1.0, 0.08),
				"particle_gravity": Vector3(0.0, 0.45, 0.0),
				"particle_height": 1.4,
			}
		&"shattered_observatory":
			return {
				"seed": 6061,
				"islands": 8,
				"cliffs": 8,
				"cottages": 2,
				"walls": 3,
				"trees": 3,
				"mushrooms": 6,
				"lamps": 5,
				"prop_tint": Color(0.88, 0.84, 1.0, 1.0),
				"lamp_color": Color(0.78, 0.70, 1.0, 1.0),
				"particle_color": Color(0.84, 0.78, 1.0, 0.88),
				"particle_dir": Vector3(0.0, 0.35, 0.0),
				"particle_gravity": Vector3(0.0, 0.06, 0.0),
				"particle_height": 3.5,
			}
		_:
			return {
				"seed": 1015,
				"islands": 6,
				"cliffs": 8,
				"cottages": 3,
				"walls": 4,
				"trees": 8,
				"mushrooms": 4,
				"lamps": 6,
				"prop_tint": Color(1.0, 1.0, 1.0, 1.0),
				"lamp_color": Color(1.0, 0.84, 0.52, 1.0),
				"particle_color": Color(1.0, 0.92, 0.62, 0.82),
				"particle_dir": Vector3(0.12, 0.25, 0.08),
				"particle_gravity": Vector3(0.0, 0.04, 0.0),
				"particle_height": 2.8,
			}
