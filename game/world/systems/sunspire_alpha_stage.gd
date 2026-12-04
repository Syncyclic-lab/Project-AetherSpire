class_name SunspireAlphaStage
extends Node3D

const ASSET_GRAND_TOWER: String = "res://assets/sunspire_alpha/sunspire_grand_tower.glb"
const ASSET_CONDUIT_FOUNTAIN: String = "res://assets/sunspire_alpha/sunspire_conduit_fountain.glb"
const ASSET_BANNER_POST: String = "res://assets/sunspire_alpha/sunspire_banner_post.glb"
const ASSET_GRASS_CLUMP: String = "res://assets/sunspire_alpha/sunspire_grass_clump.glb"
const ASSET_FLOWER_TUFT: String = "res://assets/sunspire_alpha/sunspire_flower_tuft.glb"
const SHADER_GODRAY: String = "res://shaders/sunbeam_godray.gdshader"

const GRASS_COUNT: int = 420
const FLOWER_COUNT: int = 130

var hero_prop_count: int = 0
var foliage_instance_count: int = 0
var sunbeam_count: int = 0

var _terrain: TerrainChunkBuilder = null
var _floating_crystals: Array[Node3D] = []
var _crystal_base_y: Array[float] = []
var _time: float = 0.0


static func enhance_sunspire(district_root: Node3D) -> SunspireAlphaStage:
	if district_root == null:
		return null
	var existing: SunspireAlphaStage = district_root.get_node_or_null("SunspireAlphaStage") as SunspireAlphaStage
	if existing != null:
		return existing

	var stage: SunspireAlphaStage = SunspireAlphaStage.new()
	stage.name = "SunspireAlphaStage"
	district_root.add_child(stage)
	stage._build_stage(district_root)
	return stage


func _process(delta: float) -> void:
	_time += delta
	for i: int in range(_floating_crystals.size()):
		var crystal: Node3D = _floating_crystals[i]
		if is_instance_valid(crystal):
			crystal.position.y = _crystal_base_y[i] + sin(_time * 1.85 + float(i) * 1.57) * 0.14
			crystal.rotation.y += delta * 0.55


func _build_stage(district_root: Node3D) -> void:
	_terrain = _find_terrain(district_root)
	_hide_legacy_west_spire(district_root)
	_relocate_overlapping_decorator_props(district_root)
	_spawn_grand_towers()
	_spawn_conduit_fountain()
	_spawn_banner_avenue()
	_populate_foliage_multimeshes()
	_spawn_volumetric_sunbeams()


func _find_terrain(node: Node) -> TerrainChunkBuilder:
	if node is TerrainChunkBuilder:
		return node as TerrainChunkBuilder
	for child: Node in node.get_children():
		var found: TerrainChunkBuilder = _find_terrain(child)
		if found != null:
			return found
	return null


func _ground_y(x: float, z: float, sink: float = 0.08) -> float:
	if _terrain != null:
		return _terrain.get_height_at(x, z) - sink
	return -sink


func _yaw_toward(from_pos: Vector3, target_pos: Vector3) -> float:
	var dx: float = target_pos.x - from_pos.x
	var dz: float = target_pos.z - from_pos.z
	return atan2(-dx, -dz)


func _hide_legacy_west_spire(district_root: Node3D) -> void:
	# Preserve the WestSpire node name while hiding its plain placeholder cylinder meshes.
	var west_spire: Node3D = district_root.get_node_or_null("WestSpire") as Node3D
	if west_spire == null:
		return
	for child: Node in west_spire.get_children():
		if child is MeshInstance3D:
			(child as MeshInstance3D).visible = false


func _relocate_overlapping_decorator_props(district_root: Node3D) -> void:
	var decorator: Node = district_root.get_node_or_null("DistrictAmbianceDecorator")
	if decorator == null:
		return

	var tower_west_xz: Vector2 = Vector2(-15.5, -14.5)
	var tower_east_xz: Vector2 = Vector2(17.5, -15.0)
	var fountain_xz: Vector2 = Vector2(-6.8, -1.5)
	var sightline_east_xz: Vector2 = Vector2(12.2, -9.8)
	var cottage_alt_slots: Array[Vector2] = [
		Vector2(-23.0, 11.5),
		Vector2(24.5, 13.0),
		Vector2(-24.0, -3.5),
	]
	var alt_idx: int = 0

	for child: Node in decorator.get_children():
		if not (child is Node3D) or child is GPUParticles3D or child is StaticBody3D:
			continue
		var prop: Node3D = child as Node3D
		var p2: Vector2 = Vector2(prop.position.x, prop.position.z)
		var near_west: bool = p2.distance_to(tower_west_xz) < 8.2
		var near_east: bool = p2.distance_to(tower_east_xz) < 8.4
		var near_fountain: bool = p2.distance_to(fountain_xz) < 4.5
		var blocks_east_sightline: bool = p2.distance_to(sightline_east_xz) < 4.2

		if not near_west and not near_east and not near_fountain and not blocks_east_sightline:
			continue

		if (near_west or near_east) and alt_idx < cottage_alt_slots.size() and (p2.distance_to(tower_west_xz) < 6.8 or p2.distance_to(tower_east_xz) < 6.8):
			var slot: Vector2 = cottage_alt_slots[alt_idx]
			alt_idx += 1
			prop.position = Vector3(slot.x, _ground_y(slot.x, slot.y, 0.18), slot.y)
			prop.rotation.y = _yaw_toward(prop.position, Vector3.ZERO)
		else:
			var anchor: Vector2 = fountain_xz if near_fountain else (sightline_east_xz if blocks_east_sightline else (tower_west_xz if near_west else tower_east_xz))
			var push_dir: Vector2 = p2 - anchor
			if push_dir.length_squared() < 0.01:
				push_dir = Vector2(1.0, 0.4)
			var shifted: Vector2 = anchor + push_dir.normalized() * (6.2 if near_fountain else 9.2)
			prop.position = Vector3(shifted.x, _ground_y(shifted.x, shifted.y, 0.15), shifted.y)


func _spawn_grand_towers() -> void:
	var courtyard_focus: Vector3 = Vector3(0.0, 0.0, 2.0)
	var spire_specs: Array[Dictionary] = [
		{
			"name": "SunspireWestGrandSpire",
			"pos": Vector3(-15.5, _ground_y(-15.5, -14.5, 0.16), -14.5),
			"scale": 1.0,
		},
		{
			"name": "SunspireEastObservatorySpire",
			"pos": Vector3(17.5, _ground_y(17.5, -15.0, 0.16), -15.0),
			"scale": 1.06,
		},
	]

	for spec: Dictionary in spire_specs:
		var pos: Vector3 = spec["pos"] as Vector3
		var sc: float = float(spec["scale"])
		var yaw: float = _yaw_toward(pos, courtyard_focus)
		var tower: Node3D = _spawn_hero_glb(ASSET_GRAND_TOWER, str(spec["name"]), pos, yaw, sc)
		if tower == null:
			continue
		_refine_hero_materials(tower, false)
		_add_cylinder_collider(tower, 2.95, 14.8, Vector3(0.0, 7.2, 0.0), 129)

		var porch_light: OmniLight3D = OmniLight3D.new()
		porch_light.name = "PortalWarmLight"
		porch_light.position = Vector3(0.0, 3.8, -3.5)
		porch_light.light_color = Color(1.0, 0.78, 0.38)
		porch_light.light_energy = 1.05
		porch_light.omni_range = 10.0
		porch_light.omni_attenuation = 1.6
		porch_light.shadow_enabled = false
		tower.add_child(porch_light)

		var finial_light: OmniLight3D = OmniLight3D.new()
		finial_light.name = "AstrolabeGlow"
		finial_light.position = Vector3(0.45, 15.8, 0.25)
		finial_light.light_color = Color(0.32, 0.88, 0.86)
		finial_light.light_energy = 0.95
		finial_light.omni_range = 7.5
		finial_light.shadow_enabled = false
		tower.add_child(finial_light)


func _spawn_conduit_fountain() -> void:
	var f_pos: Vector3 = Vector3(-6.8, _ground_y(-6.8, -1.5, 0.05), -1.5)
	var fountain: Node3D = _spawn_hero_glb(ASSET_CONDUIT_FOUNTAIN, "SunspireConduitFountain", f_pos, 0.24, 1.0)
	if fountain == null:
		return

	_refine_hero_materials(fountain, true)
	_add_cylinder_collider(fountain, 2.28, 1.15, Vector3(0.0, 0.56, 0.0), 129)
	_add_cylinder_collider(fountain, 0.58, 2.55, Vector3(0.0, 1.28, 0.0), 129)

	var water_light: OmniLight3D = OmniLight3D.new()
	water_light.name = "FountainArcaneGlow"
	water_light.position = Vector3(0.0, 1.68, 0.0)
	water_light.light_color = Color(0.24, 0.88, 0.86)
	water_light.light_energy = 1.15
	water_light.omni_range = 8.5
	water_light.omni_attenuation = 1.5
	water_light.shadow_enabled = false
	fountain.add_child(water_light)

	_collect_floating_crystals(fountain)


func _collect_floating_crystals(node: Node) -> void:
	if node is Node3D and node.name.begins_with("Fountain_Crystal_"):
		var n3d: Node3D = node as Node3D
		_floating_crystals.append(n3d)
		_crystal_base_y.append(n3d.position.y)
	for child: Node in node.get_children():
		_collect_floating_crystals(child)


func _spawn_banner_avenue() -> void:
	var banner_specs: Array[Array] = [
		[Vector3(-4.6, 0.0, 7.6), Vector3(0.0, 0.0, 3.0)],
		[Vector3(5.8, 0.0, 7.6), Vector3(0.0, 0.0, 3.0)],
		[Vector3(-3.8, 0.0, -3.2), Vector3(0.0, 0.0, 1.0)],
		[Vector3(3.8, 0.0, -3.2), Vector3(0.0, 0.0, 1.0)],
		[Vector3(-3.8, 0.0, -14.2), Vector3(0.0, 0.0, -10.5)],
		[Vector3(3.8, 0.0, -14.2), Vector3(0.0, 0.0, -10.5)],
	]

	for i: int in range(banner_specs.size()):
		var raw_pos: Vector3 = banner_specs[i][0] as Vector3
		var aim_target: Vector3 = banner_specs[i][1] as Vector3
		var pos: Vector3 = Vector3(raw_pos.x, _ground_y(raw_pos.x, raw_pos.z, 0.06), raw_pos.z)
		var yaw: float = _yaw_toward(pos, aim_target)
		var banner: Node3D = _spawn_hero_glb(ASSET_BANNER_POST, "SunspireBannerPost_%d" % i, pos, yaw, 1.0)
		if banner != null:
			_add_cylinder_collider(banner, 0.28, 4.0, Vector3(0.0, 2.0, 0.0), 1)


func _populate_foliage_multimeshes() -> void:
	var grass_mesh: Mesh = _prepare_foliage_mesh(ASSET_GRASS_CLUMP)
	var flower_mesh: Mesh = _prepare_foliage_mesh(ASSET_FLOWER_TUFT)
	if grass_mesh == null or flower_mesh == null:
		return

	var rng: RandomNumberGenerator = RandomNumberGenerator.new()
	rng.seed = 77101

	var grass_transforms: Array[Transform3D] = []
	var grass_colors: Array[Color] = []
	var flower_transforms: Array[Transform3D] = []
	var flower_colors: Array[Color] = []

	var total_needed: int = GRASS_COUNT + FLOWER_COUNT
	var attempts: int = 0
	while grass_transforms.size() + flower_transforms.size() < total_needed and attempts < 6000:
		attempts += 1
		var is_border_tuft: bool = (grass_transforms.size() + flower_transforms.size()) < 90
		var angle: float = rng.randf_range(0.0, TAU)
		var radius: float = rng.randf_range(12.6, 15.8) if is_border_tuft else rng.randf_range(15.2, 32.8)
		var x: float = cos(angle) * radius
		var z: float = sin(angle) * radius

		if not _is_valid_foliage_spot(x, z):
			continue

		var y: float = _ground_y(x, z, 0.04)
		var normal: Vector3 = _sample_terrain_normal(x, z)
		var yaw: float = rng.randf_range(0.0, TAU)
		var want_flower: bool = flower_transforms.size() < FLOWER_COUNT and (grass_transforms.size() >= GRASS_COUNT or rng.randf() < 0.24)
		var sc: float = rng.randf_range(1.05, 1.52) if want_flower else rng.randf_range(1.05, 1.68)

		var xform: Transform3D = _build_terrain_aligned_transform(Vector3(x, y, z), normal, yaw, sc)
		if want_flower:
			flower_transforms.append(xform)
			var warm_tint: Color = Color(
				rng.randf_range(0.94, 1.06),
				rng.randf_range(0.94, 1.04),
				rng.randf_range(0.86, 1.00),
				1.0
			)
			flower_colors.append(warm_tint)
		else:
			grass_transforms.append(xform)
			var green_tint: Color = Color(
				rng.randf_range(0.86, 1.06),
				rng.randf_range(0.94, 1.06),
				rng.randf_range(0.80, 0.96),
				1.0
			)
			grass_colors.append(green_tint)

	_create_foliage_multimesh("SunspireGrassMeadow", grass_mesh, grass_transforms, grass_colors)
	_create_foliage_multimesh("SunspireWildflowerMeadow", flower_mesh, flower_transforms, flower_colors)
	foliage_instance_count = grass_transforms.size() + flower_transforms.size()


func _is_valid_foliage_spot(x: float, z: float) -> bool:
	var radial: float = Vector2(x, z).length()
	if radial < 12.5:
		return false
	if absf(x) > 33.5 or absf(z) > 33.5:
		return false
	# Keep RuneBridge corridor clear
	if absf(x) < 3.6 and z < -15.5:
		return false
	# Keep FreezeableCanal water clear
	if x > 7.0 and x < 14.0 and z > -7.5 and z < -1.5:
		return false
	# Keep Grand Tower bases clear
	if Vector2(x + 15.5, z + 14.5).length() < 4.4:
		return false
	if Vector2(x - 17.5, z + 15.0).length() < 4.5:
		return false
	# Keep Conduit Fountain clear
	if Vector2(x + 6.8, z + 1.5).length() < 3.1:
		return false
	return true


func _sample_terrain_normal(x: float, z: float) -> Vector3:
	if _terrain == null:
		return Vector3.UP
	var eps: float = 0.45
	var h_l: float = _terrain.get_height_at(x - eps, z)
	var h_r: float = _terrain.get_height_at(x + eps, z)
	var h_d: float = _terrain.get_height_at(x, z - eps)
	var h_u: float = _terrain.get_height_at(x, z + eps)
	return Vector3(h_l - h_r, 2.0 * eps, h_d - h_u).normalized()


func _build_terrain_aligned_transform(
	pos: Vector3,
	normal: Vector3,
	yaw: float,
	uniform_scale: float
) -> Transform3D:
	var blend_up: Vector3 = Vector3.UP.lerp(normal, 0.55).normalized()
	var fwd: Vector3 = Vector3(sin(yaw), 0.0, cos(yaw))
	var right: Vector3 = blend_up.cross(fwd).normalized()
	var aligned_fwd: Vector3 = right.cross(blend_up).normalized()
	var basis: Basis = Basis(right, blend_up, aligned_fwd).scaled(Vector3.ONE * uniform_scale)
	return Transform3D(basis, pos)


func _prepare_foliage_mesh(asset_path: String) -> Mesh:
	var packed: PackedScene = load(asset_path) as PackedScene
	if packed == null:
		return null
	var temp_root: Node3D = packed.instantiate() as Node3D
	if temp_root == null:
		return null
	var mi: MeshInstance3D = _find_first_mesh_instance(temp_root)
	var out_mesh: Mesh = null
	if mi != null and mi.mesh != null:
		out_mesh = mi.mesh.duplicate() as Mesh
	temp_root.free()
	if out_mesh == null:
		return null

	var inked_shader: Shader = load(StorybookStyleLibrary.SHADER_INKED_PATH) as Shader
	if inked_shader == null:
		return out_mesh

	var grass_tex: Texture2D = load("res://assets/prototypes/textures_v4/gouache_grass_meadow.png") as Texture2D
	var cream_tex: Texture2D = load("res://assets/prototypes/textures_v4/gouache_fur_cream.png") as Texture2D

	for s: int in range(out_mesh.get_surface_count()):
		var std: StandardMaterial3D = out_mesh.surface_get_material(s) as StandardMaterial3D
		if std == null:
			continue
		var mname: String = std.resource_name.to_lower()
		var is_glow: bool = mname.contains("glow")
		var foliage_mat: ShaderMaterial = ShaderMaterial.new()
		foliage_mat.shader = inked_shader
		foliage_mat.set_shader_parameter(&"albedo_color", std.albedo_color)
		foliage_mat.set_shader_parameter(&"shadow_color", Color(0.28, 0.24, 0.30, 1.0))
		foliage_mat.set_shader_parameter(&"ink_color", Color(0.13, 0.10, 0.10, 1.0))
		foliage_mat.set_shader_parameter(&"roughness_val", std.roughness)
		foliage_mat.set_shader_parameter(&"hatch_density", 0.52)
		foliage_mat.set_shader_parameter(&"hatch_strength", 0.12 if not is_glow else 0.0)
		foliage_mat.set_shader_parameter(&"paper_grain_strength", 0.03)
		foliage_mat.set_shader_parameter(&"rim_strength", 0.18 if not is_glow else 0.0)
		foliage_mat.set_shader_parameter(&"use_vertex_ao", not is_glow)
		if is_glow:
			var em: Color = std.emission if std.emission_enabled else std.albedo_color
			foliage_mat.set_shader_parameter(&"emission_color", em)
			foliage_mat.set_shader_parameter(&"emission_strength", 0.95)
		else:
			foliage_mat.set_shader_parameter(&"emission_color", Color.BLACK)
			foliage_mat.set_shader_parameter(&"emission_strength", 0.0)
			var chosen_tex: Texture2D = cream_tex if mname.contains("furcream") else grass_tex
			if chosen_tex != null:
				foliage_mat.set_shader_parameter(&"use_texture", true)
				foliage_mat.set_shader_parameter(&"albedo_tex", chosen_tex)
				foliage_mat.set_shader_parameter(&"tex_scale", 1.5 if mname.contains("furcream") else 0.52)
				foliage_mat.set_shader_parameter(&"use_triplanar", not mname.contains("furcream"))
		out_mesh.surface_set_material(s, foliage_mat)
	return out_mesh


func _refine_hero_materials(node: Node, is_fountain: bool) -> void:
	if node is MeshInstance3D:
		var mi: MeshInstance3D = node as MeshInstance3D
		if mi.mesh != null:
			var lname: String = mi.name.to_lower()
			for s: int in range(mi.mesh.get_surface_count()):
				var mat: Material = mi.get_active_material(s)
				if mat is ShaderMaterial:
					var sm: ShaderMaterial = mat as ShaderMaterial
					var em_str: float = float(sm.get_shader_parameter(&"emission_strength"))
					if em_str > 0.5:
						var em_col_var: Variant = sm.get_shader_parameter(&"emission_color")
						var em_col: Color = em_col_var as Color if em_col_var is Color else Color.WHITE
						if is_fountain and lname.contains("water"):
							sm.set_shader_parameter(&"albedo_color", Color(0.10, 0.62, 0.72, 1.0))
							sm.set_shader_parameter(&"emission_color", Color(0.12, 0.74, 0.78, 1.0))
							sm.set_shader_parameter(&"emission_strength", 0.46)
						elif is_fountain and lname.contains("crystal"):
							sm.set_shader_parameter(&"emission_color", Color(0.20, 0.88, 0.86, 1.0))
							sm.set_shader_parameter(&"emission_strength", 1.25)
						else:
							# Rich stained glass glow that keeps iron mullions crisp without blowing out to white
							var saturated_em: Color = Color(em_col.r, em_col.g, em_col.b, 1.0)
							sm.set_shader_parameter(&"emission_color", saturated_em)
							sm.set_shader_parameter(&"emission_strength", 0.95)
	for child: Node in node.get_children():
		_refine_hero_materials(child, is_fountain)


func _find_first_mesh_instance(node: Node) -> MeshInstance3D:
	if node is MeshInstance3D:
		return node as MeshInstance3D
	for child: Node in node.get_children():
		var found: MeshInstance3D = _find_first_mesh_instance(child)
		if found != null:
			return found
	return null


func _create_foliage_multimesh(
	node_name: String,
	mesh: Mesh,
	transforms: Array[Transform3D],
	colors: Array[Color]
) -> void:
	if transforms.is_empty():
		return
	var mm: MultiMesh = MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_colors = true
	mm.mesh = mesh
	mm.instance_count = transforms.size()
	for i: int in range(transforms.size()):
		mm.set_instance_transform(i, transforms[i])
		mm.set_instance_color(i, colors[i])

	var mmi: MultiMeshInstance3D = MultiMeshInstance3D.new()
	mmi.name = node_name
	mmi.multimesh = mm
	mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mmi.custom_aabb = AABB(Vector3(-38.0, -4.0, -38.0), Vector3(76.0, 20.0, 76.0))
	add_child(mmi)


func _spawn_volumetric_sunbeams() -> void:
	var godray_shader: Shader = load(SHADER_GODRAY) as Shader
	if godray_shader == null:
		return

	var ray_mat: ShaderMaterial = ShaderMaterial.new()
	ray_mat.shader = godray_shader
	ray_mat.set_shader_parameter(&"ray_color", Color(1.0, 0.89, 0.56, 1.0))
	ray_mat.set_shader_parameter(&"intensity", 0.16)
	ray_mat.set_shader_parameter(&"soft_scroll_speed", 0.045)
	ray_mat.set_shader_parameter(&"fresnel_power", 2.4)
	ray_mat.set_shader_parameter(&"stripe_frequency", 5.0)

	var shaft_mesh: QuadMesh = QuadMesh.new()
	shaft_mesh.size = Vector2(5.6, 26.0)
	shaft_mesh.material = ray_mat

	var beam_positions: Array[Vector3] = [
		Vector3(-10.5, 10.5, -7.5),
		Vector3(1.5, 10.8, -8.5),
		Vector3(12.8, 10.5, -9.8),
		Vector3(-4.8, 10.2, 1.8),
	]
	for i: int in range(beam_positions.size()):
		var beam: MeshInstance3D = MeshInstance3D.new()
		beam.name = "VolumetricSunbeam_%d" % i
		beam.mesh = shaft_mesh
		beam.position = beam_positions[i]
		beam.rotation = Vector3(0.32, 0.12, -0.42)
		beam.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(beam)
		sunbeam_count += 1


func _spawn_hero_glb(
	asset_path: String,
	node_name: String,
	pos: Vector3,
	yaw: float,
	uniform_scale: float
) -> Node3D:
	var packed: PackedScene = load(asset_path) as PackedScene
	if packed == null:
		return null
	var inst: Node3D = packed.instantiate() as Node3D
	if inst == null:
		return null
	inst.name = node_name
	inst.position = pos
	inst.rotation.y = yaw
	inst.scale = Vector3.ONE * uniform_scale
	add_child(inst)
	StorybookStyleLibrary.apply_inked_style(inst, false, Color.WHITE)
	hero_prop_count += 1
	return inst


func _add_cylinder_collider(
	parent: Node3D,
	radius: float,
	height: float,
	offset: Vector3,
	layer_mask: int
) -> void:
	var body: StaticBody3D = StaticBody3D.new()
	body.name = "HeroCollider"
	body.collision_layer = layer_mask
	body.collision_mask = 0
	var cs: CollisionShape3D = CollisionShape3D.new()
	var cyl: CylinderShape3D = CylinderShape3D.new()
	cyl.radius = radius
	cyl.height = height
	cs.shape = cyl
	cs.position = offset
	body.add_child(cs)
	parent.add_child(body)
