extends Area3D

@export var speed: float = 34.0
@export var max_lifetime: float = 2.4

const PYRE_BOLT_ID: StringName = &"pyre_ember_bolt"
const FROST_LANCE_ID: StringName = &"frost_glacier_lance"
const PYRE_SHADER_PATH: String = "res://shaders/spell_pyre_bolt.gdshader"
const FROST_SHADER_PATH: String = "res://shaders/spell_frost_lance.gdshader"

static var _cached_pyre_comet_mesh: ArrayMesh = null
static var _cached_frost_spear_mesh: ArrayMesh = null
static var _cached_ice_shard_mesh: ArrayMesh = null
static var _cached_flame_ribbon_tex: GradientTexture2D = null
static var _cached_soft_glow_tex: GradientTexture2D = null

var _spell: SpellData = null
var _caster: Node3D = null
var _direction: Vector3 = Vector3.FORWARD
var _spell_power: float = 12.0
var _crit_chance: float = 0.08
var _elapsed: float = 0.0
var _impacted: bool = false
var _is_pyre_bolt: bool = false
var _is_frost_lance: bool = false
var _orbit_pivot: Node3D = null
var _orbit_shards: Array[MeshInstance3D] = []
var _base_light_energy: float = 2.4

@onready var _core_mesh: MeshInstance3D = $CoreMesh
@onready var _particles: GPUParticles3D = $TrailParticles
@onready var _light: OmniLight3D = $FlashLight


func _ready() -> void:
	collision_layer = 8 # Layer 4: SpellHitbox
	collision_mask = 1 | 4 | 16 # WorldStatic + Enemy + DestructibleIntact
	body_entered.connect(_on_body_entered)


func launch(
	spell: SpellData,
	caster: Node3D,
	origin: Vector3,
	direction: Vector3,
	_aim_target: Vector3,
	spell_power: float,
	crit_chance: float
) -> void:
	_spell = spell
	_caster = caster
	_direction = direction.normalized() if direction.length_squared() > 0.0001 else Vector3.FORWARD
	_spell_power = spell_power
	_crit_chance = crit_chance
	global_position = origin
	_safe_look_at(self, origin, _direction)

	if _core_mesh == null:
		_core_mesh = get_node_or_null("CoreMesh") as MeshInstance3D
	if _particles == null:
		_particles = get_node_or_null("TrailParticles") as GPUParticles3D
	if _light == null:
		_light = get_node_or_null("FlashLight") as OmniLight3D

	if spell != null and spell.id == PYRE_BOLT_ID:
		_is_pyre_bolt = true
		_setup_pyre_ember_bolt(origin)
	elif spell != null and spell.id == FROST_LANCE_ID:
		_is_frost_lance = true
		_setup_frost_glacier_lance(origin)
	else:
		_setup_default_projectile(spell)


func _physics_process(delta: float) -> void:
	if _impacted:
		return
	_elapsed += delta
	global_position += _direction * speed * delta

	if _is_pyre_bolt:
		if _orbit_pivot != null:
			_orbit_pivot.rotate_z(delta * 16.5)
		if _light != null:
			_light.light_energy = _base_light_energy + 0.45 * sin(_elapsed * 38.0)
	elif _is_frost_lance:
		if _core_mesh != null:
			_core_mesh.rotate_z(delta * 4.5)
		if _orbit_pivot != null:
			_orbit_pivot.rotate_z(delta * 11.5)
		for shard: MeshInstance3D in _orbit_shards:
			shard.rotate_z(delta * 9.0)
		if _light != null:
			_light.light_energy = _base_light_energy + 0.25 * sin(_elapsed * 26.0)

	if _elapsed >= max_lifetime:
		queue_free()


func _on_body_entered(body: Node3D) -> void:
	if _impacted or body == _caster or _spell == null:
		return
	_impacted = true

	if body is DamageableTarget:
		var target: DamageableTarget = body as DamageableTarget
		target.apply_spell_hit(_spell, _spell_power, _crit_chance, _direction)
	elif body is DestructibleProp:
		var prop: DestructibleProp = body as DestructibleProp
		prop.apply_spell_impact(
			global_position,
			_spell.destruction_force,
			_spell.school,
			_spell.get_scaled_damage(_spell_power)
		)
	elif body is EnvironmentalHazard:
		var hazard: EnvironmentalHazard = body as EnvironmentalHazard
		hazard.apply_spell_impact(
			global_position,
			_spell.destruction_force,
			_spell.school,
			_spell.get_scaled_damage(_spell_power)
		)

	if _spell.destruction_force >= 12.0:
		_apply_radial_prop_splash(global_position, 2.2)

	if _is_pyre_bolt:
		_spawn_pyre_impact_burst(global_position)
	elif _is_frost_lance:
		_spawn_frost_impact_burst(global_position)

	queue_free()


func _apply_radial_prop_splash(center: Vector3, radius: float) -> void:
	for node: Node in get_tree().get_nodes_in_group(&"destructible_props"):
		var prop: DestructibleProp = node as DestructibleProp
		if prop != null and not prop.is_fractured:
			if prop.global_position.distance_to(center) <= radius:
				prop.apply_spell_impact(
					center,
					_spell.destruction_force * 0.85,
					_spell.school,
					_spell.get_scaled_damage(_spell_power) * 0.65
				)


func _setup_default_projectile(spell: SpellData) -> void:
	var col: Color = SpellData.get_school_color(spell.school) if spell != null else Color.WHITE
	var mat: StandardMaterial3D = StandardMaterial3D.new()
	mat.albedo_color = col
	mat.emission_enabled = true
	mat.emission = col
	mat.emission_energy_multiplier = 3.0
	if _core_mesh != null:
		_core_mesh.material_override = mat
	if _light != null:
		_light.light_color = col
		_base_light_energy = _light.light_energy
	if _particles != null:
		var base_pmat: ParticleProcessMaterial = _particles.process_material as ParticleProcessMaterial
		var pmat: ParticleProcessMaterial = base_pmat.duplicate() as ParticleProcessMaterial if base_pmat != null else ParticleProcessMaterial.new()
		pmat.color = col
		_particles.process_material = pmat
		_particles.emitting = true


func _setup_pyre_ember_bolt(origin: Vector3) -> void:
	_spawn_pyre_muzzle_flare(origin)

	# 1. Elongated blazing teardrop comet core
	if _core_mesh != null:
		_core_mesh.mesh = _get_pyre_comet_mesh()
		var pyre_shader: Shader = load(PYRE_SHADER_PATH) as Shader
		if pyre_shader != null:
			var smat: ShaderMaterial = ShaderMaterial.new()
			smat.shader = pyre_shader
			smat.set_shader_parameter(&"dissolve_amount", 0.0)
			smat.set_shader_parameter(&"hdr_boost", 2.25)
			_core_mesh.material_override = smat

	# 2. Two angled orbiting flame ribbon rings spinning rapidly around the flight axis
	_orbit_pivot = Node3D.new()
	_orbit_pivot.name = &"PyreOrbitRibbons"
	add_child(_orbit_pivot)

	var ribbon_mat: StandardMaterial3D = StandardMaterial3D.new()
	ribbon_mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	ribbon_mat.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	ribbon_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	ribbon_mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	ribbon_mat.albedo_color = Color(1.9, 0.72, 0.14, 0.85)
	ribbon_mat.albedo_texture = _get_flame_ribbon_texture()

	for i: int in range(2):
		var ring_mesh: TorusMesh = TorusMesh.new()
		ring_mesh.inner_radius = 0.23
		ring_mesh.outer_radius = 0.258
		ring_mesh.rings = 24
		ring_mesh.ring_segments = 6
		var ring_inst: MeshInstance3D = MeshInstance3D.new()
		ring_inst.name = &"FlameRibbon_%d" % i
		ring_inst.mesh = ring_mesh
		ring_inst.material_override = ribbon_mat
		ring_inst.scale = Vector3(1.02, 0.65, 1.45)
		if i == 0:
			ring_inst.rotation = Vector3(0.56, 0.28, 0.0)
		else:
			ring_inst.rotation = Vector3(-0.56, -0.28, PI * 0.5)
		_orbit_pivot.add_child(ring_inst)

	# 3. Twin GPUParticles3D trails: soft radial billowing ember-orange fire smoke + velocity-aligned gold-white sparks
	if _particles != null:
		var smoke_pmat: ParticleProcessMaterial = ParticleProcessMaterial.new()
		smoke_pmat.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_SPHERE
		smoke_pmat.emission_sphere_radius = 0.12
		smoke_pmat.direction = Vector3(0.0, 0.0, 1.0)
		smoke_pmat.spread = 18.0
		smoke_pmat.initial_velocity_min = 1.2
		smoke_pmat.initial_velocity_max = 3.2
		smoke_pmat.gravity = Vector3(0.0, 1.2, 0.0)
		smoke_pmat.scale_min = 0.75
		smoke_pmat.scale_max = 1.45
		smoke_pmat.color_ramp = _make_color_ramp(
			PackedFloat32Array([0.0, 0.32, 0.72, 1.0]),
			PackedColorArray([
				Color(1.0, 0.58, 0.14, 0.42),
				Color(0.95, 0.26, 0.04, 0.30),
				Color(0.42, 0.06, 0.02, 0.16),
				Color(0.14, 0.03, 0.02, 0.0),
			])
		)
		smoke_pmat.scale_curve = _make_scale_curve(0.45, 1.45, 2.0)

		var smoke_quad: QuadMesh = QuadMesh.new()
		smoke_quad.size = Vector2(0.38, 0.38)

		var smoke_draw_mat: StandardMaterial3D = _make_soft_billboard_material(Color(1.35, 1.05, 0.85, 1.0), true)

		_particles.amount = 48
		_particles.lifetime = 0.48
		_particles.local_coords = false
		_particles.visibility_aabb = AABB(Vector3(-8.0, -8.0, -8.0), Vector3(16.0, 16.0, 16.0))
		_particles.process_material = smoke_pmat
		_particles.draw_pass_1 = smoke_quad
		_particles.material_override = smoke_draw_mat
		_particles.emitting = true

	var spark_trail: GPUParticles3D = GPUParticles3D.new()
	spark_trail.name = &"CracklingSparkTrail"
	spark_trail.amount = 44
	spark_trail.lifetime = 0.34
	spark_trail.local_coords = false
	spark_trail.visibility_aabb = AABB(Vector3(-8.0, -8.0, -8.0), Vector3(16.0, 16.0, 16.0))

	var spark_pmat: ParticleProcessMaterial = ParticleProcessMaterial.new()
	spark_pmat.particle_flag_align_y = true
	spark_pmat.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_SPHERE
	spark_pmat.emission_sphere_radius = 0.14
	spark_pmat.direction = Vector3(0.0, 0.0, 1.0)
	spark_pmat.spread = 42.0
	spark_pmat.initial_velocity_min = 2.8
	spark_pmat.initial_velocity_max = 6.5
	spark_pmat.gravity = Vector3(0.0, -2.2, 0.0)
	spark_pmat.damping_min = 1.5
	spark_pmat.damping_max = 3.0
	spark_pmat.scale_min = 0.55
	spark_pmat.scale_max = 1.25
	spark_pmat.color_ramp = _make_color_ramp(
		PackedFloat32Array([0.0, 0.45, 1.0]),
		PackedColorArray([
			Color(1.0, 0.98, 0.80, 1.0),
			Color(1.0, 0.56, 0.12, 0.92),
			Color(1.0, 0.18, 0.02, 0.0),
		])
	)
	spark_pmat.scale_curve = _make_scale_curve(1.0, 0.75, 0.0)

	var spark_mesh: SphereMesh = SphereMesh.new()
	spark_mesh.radius = 0.022
	spark_mesh.height = 0.14
	spark_mesh.radial_segments = 6
	spark_mesh.rings = 3

	var spark_mat: StandardMaterial3D = StandardMaterial3D.new()
	spark_mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	spark_mat.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	spark_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	spark_mat.vertex_color_use_as_albedo = true
	spark_mat.albedo_color = Color(2.2, 1.8, 1.2, 1.0)

	spark_trail.process_material = spark_pmat
	spark_trail.draw_pass_1 = spark_mesh
	spark_trail.material_override = spark_mat
	add_child(spark_trail)
	spark_trail.emitting = true

	# 4. Warm dynamic OmniLight3D
	if _light != null:
		_light.light_color = Color(1.0, 0.50, 0.14, 1.0)
		_base_light_energy = 2.6
		_light.light_energy = _base_light_energy
		_light.omni_range = 6.5


func _setup_frost_glacier_lance(origin: Vector3) -> void:
	_spawn_frost_muzzle_halo(origin)

	var frost_shader: Shader = load(FROST_SHADER_PATH) as Shader
	var frost_mat: ShaderMaterial = null
	if frost_shader != null:
		frost_mat = ShaderMaterial.new()
		frost_mat.shader = frost_shader
		frost_mat.set_shader_parameter(&"hdr_boost", 1.42)

	# 1. Sharp faceted crystalline ice spearhead
	if _core_mesh != null:
		_core_mesh.mesh = _get_frost_spear_mesh()
		if frost_mat != null:
			_core_mesh.material_override = frost_mat

	# 2. Three orbiting mini ice-shard crystals spiraling around the shaft
	_orbit_pivot = Node3D.new()
	_orbit_pivot.name = &"FrostOrbitShards"
	add_child(_orbit_pivot)
	_orbit_shards.clear()

	var shard_mesh: ArrayMesh = _get_ice_shard_mesh()
	for i: int in range(3):
		var angle: float = float(i) * (TAU / 3.0)
		var shard: MeshInstance3D = MeshInstance3D.new()
		shard.name = &"OrbitIceShard_%d" % i
		shard.mesh = shard_mesh
		if frost_mat != null:
			shard.material_override = frost_mat
		shard.position = Vector3(cos(angle) * 0.27, sin(angle) * 0.27, 0.08)
		shard.rotation = Vector3(-0.26, 0.0, angle)
		shard.scale = Vector3.ONE * 0.72
		_orbit_pivot.add_child(shard)
		_orbit_shards.append(shard)

	# 3. Twin GPUParticles3D trails: glittering diamond ice-dust + swirling soft glacial vapor mist
	if _particles != null:
		var dust_pmat: ParticleProcessMaterial = ParticleProcessMaterial.new()
		dust_pmat.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_SPHERE
		dust_pmat.emission_sphere_radius = 0.18
		dust_pmat.direction = Vector3(0.0, 0.0, 1.0)
		dust_pmat.spread = 30.0
		dust_pmat.initial_velocity_min = 1.2
		dust_pmat.initial_velocity_max = 3.4
		dust_pmat.gravity = Vector3(0.0, -0.45, 0.0)
		dust_pmat.angular_velocity_min = -280.0
		dust_pmat.angular_velocity_max = 280.0
		dust_pmat.scale_min = 0.14
		dust_pmat.scale_max = 0.28
		dust_pmat.color_ramp = _make_color_ramp(
			PackedFloat32Array([0.0, 0.45, 1.0]),
			PackedColorArray([
				Color(0.95, 0.99, 1.0, 1.0),
				Color(0.26, 0.85, 1.0, 0.90),
				Color(0.08, 0.40, 0.92, 0.0),
			])
		)
		dust_pmat.scale_curve = _make_scale_curve(0.9, 1.15, 0.0)

		var dust_draw_mat: StandardMaterial3D = StandardMaterial3D.new()
		dust_draw_mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		dust_draw_mat.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
		dust_draw_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		dust_draw_mat.vertex_color_use_as_albedo = true
		dust_draw_mat.albedo_color = Color(1.5, 2.0, 2.3, 1.0)

		_particles.amount = 54
		_particles.lifetime = 0.48
		_particles.local_coords = false
		_particles.visibility_aabb = AABB(Vector3(-8.0, -8.0, -8.0), Vector3(16.0, 16.0, 16.0))
		_particles.process_material = dust_pmat
		_particles.draw_pass_1 = shard_mesh
		_particles.material_override = dust_draw_mat
		_particles.emitting = true

	var vapor_trail: GPUParticles3D = GPUParticles3D.new()
	vapor_trail.name = &"GlacialVaporTrail"
	vapor_trail.amount = 34
	vapor_trail.lifetime = 0.58
	vapor_trail.local_coords = false
	vapor_trail.visibility_aabb = AABB(Vector3(-8.0, -8.0, -8.0), Vector3(16.0, 16.0, 16.0))

	var vapor_pmat: ParticleProcessMaterial = ParticleProcessMaterial.new()
	vapor_pmat.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_SPHERE
	vapor_pmat.emission_sphere_radius = 0.14
	vapor_pmat.direction = Vector3(0.0, 0.0, 1.0)
	vapor_pmat.spread = 22.0
	vapor_pmat.initial_velocity_min = 0.8
	vapor_pmat.initial_velocity_max = 2.2
	vapor_pmat.tangential_accel_min = 1.2
	vapor_pmat.tangential_accel_max = 2.4
	vapor_pmat.gravity = Vector3(0.0, 0.35, 0.0)
	vapor_pmat.scale_min = 0.75
	vapor_pmat.scale_max = 1.45
	vapor_pmat.color_ramp = _make_color_ramp(
		PackedFloat32Array([0.0, 0.55, 1.0]),
		PackedColorArray([
			Color(0.55, 0.92, 1.0, 0.24),
			Color(0.20, 0.72, 0.96, 0.14),
			Color(0.08, 0.40, 0.88, 0.0),
		])
	)
	vapor_pmat.scale_curve = _make_scale_curve(0.5, 1.45, 2.0)

	var vapor_quad: QuadMesh = QuadMesh.new()
	vapor_quad.size = Vector2(0.40, 0.40)

	var vapor_mat: StandardMaterial3D = _make_soft_billboard_material(Color(0.75, 1.05, 1.25, 1.0), true)

	vapor_trail.process_material = vapor_pmat
	vapor_trail.draw_pass_1 = vapor_quad
	vapor_trail.material_override = vapor_mat
	add_child(vapor_trail)
	vapor_trail.emitting = true

	# 4. Crisp cyan-white OmniLight3D
	if _light != null:
		_light.light_color = Color(0.38, 0.90, 1.0, 1.0)
		_base_light_energy = 2.4
		_light.light_energy = _base_light_energy
		_light.omni_range = 6.2


func _get_vfx_parent() -> Node:
	if get_parent() != null:
		return get_parent()
	if get_tree() != null and get_tree().current_scene != null:
		return get_tree().current_scene
	return null


func _spawn_pyre_muzzle_flare(origin: Vector3) -> void:
	var vfx_parent: Node = _get_vfx_parent()
	if vfx_parent == null:
		return
	var flare: PyreMuzzleFlare = PyreMuzzleFlare.new()
	flare.name = &"PyreMuzzleFlare"
	vfx_parent.add_child(flare)
	flare.global_position = origin
	_safe_look_at(flare, origin, _direction)
	flare.setup()


func _spawn_frost_muzzle_halo(origin: Vector3) -> void:
	var vfx_parent: Node = _get_vfx_parent()
	if vfx_parent == null:
		return
	var halo: FrostMuzzleHalo = FrostMuzzleHalo.new()
	halo.name = &"FrostMuzzleHalo"
	vfx_parent.add_child(halo)
	halo.global_position = origin
	_safe_look_at(halo, origin, _direction)
	halo.setup(_get_ice_shard_mesh())


func _spawn_pyre_impact_burst(pos: Vector3) -> void:
	var vfx_parent: Node = _get_vfx_parent()
	if vfx_parent == null:
		return
	var burst: PyreImpactBurst = PyreImpactBurst.new()
	burst.name = &"PyreImpactBurst"
	vfx_parent.add_child(burst)
	burst.global_position = pos
	burst.setup(load(PYRE_SHADER_PATH) as Shader)


func _spawn_frost_impact_burst(pos: Vector3) -> void:
	var vfx_parent: Node = _get_vfx_parent()
	if vfx_parent == null:
		return
	var burst: FrostImpactBurst = FrostImpactBurst.new()
	burst.name = &"FrostImpactBurst"
	vfx_parent.add_child(burst)
	burst.global_position = pos
	burst.setup(_get_ice_shard_mesh(), _get_soft_glow_texture())


static func _safe_look_at(node: Node3D, pos: Vector3, dir: Vector3) -> void:
	var safe_dir: Vector3 = dir.normalized() if dir.length_squared() > 0.0001 else Vector3.FORWARD
	var up_axis: Vector3 = Vector3.RIGHT if absf(safe_dir.dot(Vector3.UP)) > 0.98 else Vector3.UP
	if node.is_inside_tree():
		node.look_at(pos + safe_dir, up_axis)
	else:
		node.look_at_from_position(pos, pos + safe_dir, up_axis)


static func _make_color_ramp(offsets: PackedFloat32Array, colors: PackedColorArray) -> GradientTexture1D:
	var grad: Gradient = Gradient.new()
	grad.offsets = offsets
	grad.colors = colors
	var tex: GradientTexture1D = GradientTexture1D.new()
	tex.gradient = grad
	return tex


static func _make_scale_curve(start_v: float, mid_v: float, end_v: float) -> CurveTexture:
	var curve: Curve = Curve.new()
	curve.add_point(Vector2(0.0, start_v))
	curve.add_point(Vector2(0.35, mid_v))
	curve.add_point(Vector2(1.0, end_v))
	var tex: CurveTexture = CurveTexture.new()
	tex.curve = curve
	return tex


static func _make_soft_billboard_material(tint: Color, additive: bool) -> StandardMaterial3D:
	var mat: StandardMaterial3D = StandardMaterial3D.new()
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.blend_mode = BaseMaterial3D.BLEND_MODE_ADD if additive else BaseMaterial3D.BLEND_MODE_MIX
	mat.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
	mat.billboard_keep_scale = true
	mat.vertex_color_use_as_albedo = true
	mat.albedo_color = tint
	mat.albedo_texture = _get_soft_glow_texture()
	return mat


static func _get_soft_glow_texture() -> GradientTexture2D:
	if _cached_soft_glow_tex != null:
		return _cached_soft_glow_tex
	var grad: Gradient = Gradient.new()
	grad.offsets = PackedFloat32Array([0.0, 0.35, 0.72, 1.0])
	grad.colors = PackedColorArray([
		Color(1.0, 1.0, 1.0, 1.0),
		Color(1.0, 1.0, 1.0, 0.65),
		Color(1.0, 1.0, 1.0, 0.16),
		Color(1.0, 1.0, 1.0, 0.0),
	])
	var tex: GradientTexture2D = GradientTexture2D.new()
	tex.gradient = grad
	tex.width = 64
	tex.height = 64
	tex.fill = GradientTexture2D.FILL_RADIAL
	tex.fill_from = Vector2(0.5, 0.5)
	tex.fill_to = Vector2(0.98, 0.5)
	_cached_soft_glow_tex = tex
	return _cached_soft_glow_tex


static func _get_flame_ribbon_texture() -> GradientTexture2D:
	if _cached_flame_ribbon_tex != null:
		return _cached_flame_ribbon_tex
	var grad: Gradient = Gradient.new()
	grad.offsets = PackedFloat32Array([0.0, 0.25, 0.55, 1.0])
	grad.colors = PackedColorArray([
		Color(1.0, 0.35, 0.04, 0.0),
		Color(1.0, 0.52, 0.08, 0.95),
		Color(1.0, 0.95, 0.65, 1.0),
		Color(1.0, 0.25, 0.02, 0.0),
	])
	var tex: GradientTexture2D = GradientTexture2D.new()
	tex.gradient = grad
	tex.width = 64
	tex.height = 64
	tex.fill = GradientTexture2D.FILL_LINEAR
	tex.fill_from = Vector2(0.0, 0.0)
	tex.fill_to = Vector2(1.0, 0.0)
	_cached_flame_ribbon_tex = tex
	return _cached_flame_ribbon_tex


static func _get_pyre_comet_mesh() -> ArrayMesh:
	if _cached_pyre_comet_mesh != null:
		return _cached_pyre_comet_mesh
	var st: SurfaceTool = SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var rings: int = 16
	var segments: int = 20
	for i: int in range(rings + 1):
		var t: float = float(i) / float(rings)
		var z: float = lerpf(-0.32, 0.58, t)
		var r: float = 0.21 * sin(pow(t, 0.55) * PI)
		if i == 0 or i == rings:
			r = 0.0
		for j: int in range(segments + 1):
			var u: float = float(j) / float(segments)
			var theta: float = u * TAU
			var v: Vector3 = Vector3(cos(theta) * r, sin(theta) * r, z)
			st.set_uv(Vector2(u, t))
			st.add_vertex(v)

	var stride: int = segments + 1
	for i: int in range(rings):
		for j: int in range(segments):
			var a: int = i * stride + j
			var b: int = (i + 1) * stride + j
			var c: int = (i + 1) * stride + (j + 1)
			var d: int = i * stride + (j + 1)
			st.add_index(a)
			st.add_index(d)
			st.add_index(b)
			st.add_index(d)
			st.add_index(c)
			st.add_index(b)

	st.generate_normals()
	_cached_pyre_comet_mesh = st.commit()
	return _cached_pyre_comet_mesh


static func _get_frost_spear_mesh() -> ArrayMesh:
	if _cached_frost_spear_mesh != null:
		return _cached_frost_spear_mesh
	var stations: Array[Vector2] = [
		Vector2(-0.62, 0.0),   # Razor spear tip
		Vector2(-0.18, 0.165), # Hexagonal guard shoulder
		Vector2(-0.08, 0.145), # Facet bevel waist
		Vector2(0.26, 0.115),  # Crystalline shaft
		Vector2(0.58, 0.0),    # Tapered rear crystal point
	]
	_cached_frost_spear_mesh = _build_faceted_lathe_mesh(stations, 6)
	return _cached_frost_spear_mesh


static func _get_ice_shard_mesh() -> ArrayMesh:
	if _cached_ice_shard_mesh != null:
		return _cached_ice_shard_mesh
	var stations: Array[Vector2] = [
		Vector2(-0.14, 0.0),
		Vector2(-0.03, 0.048),
		Vector2(0.05, 0.038),
		Vector2(0.14, 0.0),
	]
	_cached_ice_shard_mesh = _build_faceted_lathe_mesh(stations, 6)
	return _cached_ice_shard_mesh


static func _build_faceted_lathe_mesh(stations: Array[Vector2], sides: int) -> ArrayMesh:
	var st: SurfaceTool = SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var ring_count: int = stations.size()
	for i: int in range(ring_count - 1):
		var z0: float = stations[i].x
		var r0: float = stations[i].y
		var z1: float = stations[i + 1].x
		var r1: float = stations[i + 1].y
		var v0_t: float = float(i) / float(ring_count - 1)
		var v1_t: float = float(i + 1) / float(ring_count - 1)

		for j: int in range(sides):
			var u0: float = float(j) / float(sides)
			var u1: float = float(j + 1) / float(sides)
			var a0: float = u0 * TAU
			var a1: float = u1 * TAU
			var pa: Vector3 = Vector3(cos(a0) * r0, sin(a0) * r0, z0)
			var pd: Vector3 = Vector3(cos(a1) * r0, sin(a1) * r0, z0)
			var pb: Vector3 = Vector3(cos(a0) * r1, sin(a0) * r1, z1)
			var pc: Vector3 = Vector3(cos(a1) * r1, sin(a1) * r1, z1)

			if r0 > 0.0001:
				st.set_uv(Vector2(u0, v0_t))
				st.add_vertex(pa)
				st.set_uv(Vector2(u1, v0_t))
				st.add_vertex(pd)
				st.set_uv(Vector2(u0, v1_t))
				st.add_vertex(pb)
			if r1 > 0.0001:
				st.set_uv(Vector2(u1, v0_t))
				st.add_vertex(pd)
				st.set_uv(Vector2(u1, v1_t))
				st.add_vertex(pc)
				st.set_uv(Vector2(u0, v1_t))
				st.add_vertex(pb)

	st.generate_normals()
	return st.commit()


class PyreMuzzleFlare extends Node3D:
	const LIFETIME: float = 0.35
	var _elapsed: float = 0.0
	var _halo: MeshInstance3D = null
	var _halo_mat: StandardMaterial3D = null
	var _light: OmniLight3D = null

	func setup() -> void:
		var torus: TorusMesh = TorusMesh.new()
		torus.inner_radius = 0.86
		torus.outer_radius = 1.0
		torus.rings = 24
		torus.ring_segments = 6

		_halo_mat = StandardMaterial3D.new()
		_halo_mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		_halo_mat.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
		_halo_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		_halo_mat.cull_mode = BaseMaterial3D.CULL_DISABLED
		_halo_mat.albedo_color = Color(2.1, 1.05, 0.24, 0.92)

		_halo = MeshInstance3D.new()
		_halo.mesh = torus
		_halo.material_override = _halo_mat
		_halo.rotate_x(PI * 0.5)
		_halo.scale = Vector3.ONE * 0.12
		add_child(_halo)

		var sparks: GPUParticles3D = GPUParticles3D.new()
		sparks.amount = 24
		sparks.lifetime = 0.28
		sparks.one_shot = true
		sparks.explosiveness = 0.96
		sparks.visibility_aabb = AABB(Vector3(-4.0, -4.0, -4.0), Vector3(8.0, 8.0, 8.0))

		var pmat: ParticleProcessMaterial = ParticleProcessMaterial.new()
		pmat.particle_flag_align_y = true
		pmat.direction = Vector3(0.0, 0.0, -1.0)
		pmat.spread = 48.0
		pmat.initial_velocity_min = 4.2
		pmat.initial_velocity_max = 9.0
		pmat.gravity = Vector3(0.0, -2.8, 0.0)
		pmat.damping_min = 2.0
		pmat.damping_max = 4.0
		pmat.color = Color(1.0, 0.82, 0.30, 1.0)

		var smesh: SphereMesh = SphereMesh.new()
		smesh.radius = 0.022
		smesh.height = 0.12
		smesh.radial_segments = 6
		smesh.rings = 3

		var smat: StandardMaterial3D = StandardMaterial3D.new()
		smat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		smat.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
		smat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		smat.vertex_color_use_as_albedo = true
		smat.albedo_color = Color(2.2, 1.6, 0.9, 1.0)

		sparks.process_material = pmat
		sparks.draw_pass_1 = smesh
		sparks.material_override = smat
		add_child(sparks)
		sparks.emitting = true

		_light = OmniLight3D.new()
		_light.light_color = Color(1.0, 0.54, 0.16, 1.0)
		_light.light_energy = 3.2
		_light.omni_range = 5.2
		add_child(_light)

	func _process(delta: float) -> void:
		_elapsed += delta
		var t: float = clampf(_elapsed / LIFETIME, 0.0, 1.0)
		var ease_out: float = 1.0 - pow(1.0 - t, 3.0)
		var fade: float = 1.0 - (t * t)
		if _halo != null:
			_halo.scale = Vector3.ONE * lerpf(0.12, 0.56, ease_out)
		if _halo_mat != null:
			_halo_mat.albedo_color = Color(2.1 * fade, 1.05 * fade, 0.24 * fade, 0.92 * fade)
		if _light != null:
			_light.light_energy = lerpf(3.2, 0.0, t)
		if _elapsed >= LIFETIME:
			queue_free()


class FrostMuzzleHalo extends Node3D:
	const LIFETIME: float = 0.35
	var _elapsed: float = 0.0
	var _halo: MeshInstance3D = null
	var _halo_mat: StandardMaterial3D = null
	var _light: OmniLight3D = null

	func setup(shard_mesh: ArrayMesh) -> void:
		var hex_ring: TorusMesh = TorusMesh.new()
		hex_ring.inner_radius = 0.86
		hex_ring.outer_radius = 1.0
		hex_ring.rings = 6
		hex_ring.ring_segments = 4

		_halo_mat = StandardMaterial3D.new()
		_halo_mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		_halo_mat.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
		_halo_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		_halo_mat.cull_mode = BaseMaterial3D.CULL_DISABLED
		_halo_mat.albedo_color = Color(0.65, 1.85, 2.35, 0.95)

		_halo = MeshInstance3D.new()
		_halo.mesh = hex_ring
		_halo.material_override = _halo_mat
		_halo.rotate_x(PI * 0.5)
		_halo.scale = Vector3.ONE * 0.12
		add_child(_halo)

		var crystals: GPUParticles3D = GPUParticles3D.new()
		crystals.amount = 20
		crystals.lifetime = 0.28
		crystals.one_shot = true
		crystals.explosiveness = 0.96
		crystals.visibility_aabb = AABB(Vector3(-4.0, -4.0, -4.0), Vector3(8.0, 8.0, 8.0))

		var pmat: ParticleProcessMaterial = ParticleProcessMaterial.new()
		pmat.direction = Vector3(0.0, 0.0, -1.0)
		pmat.spread = 50.0
		pmat.initial_velocity_min = 3.4
		pmat.initial_velocity_max = 7.8
		pmat.angular_velocity_min = -360.0
		pmat.angular_velocity_max = 360.0
		pmat.gravity = Vector3(0.0, -2.0, 0.0)
		pmat.scale_min = 0.22
		pmat.scale_max = 0.45
		pmat.color = Color(0.75, 0.96, 1.0, 1.0)

		var cmat: StandardMaterial3D = StandardMaterial3D.new()
		cmat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		cmat.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
		cmat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		cmat.vertex_color_use_as_albedo = true
		cmat.albedo_color = Color(1.2, 1.95, 2.35, 1.0)

		crystals.process_material = pmat
		crystals.draw_pass_1 = shard_mesh
		crystals.material_override = cmat
		add_child(crystals)
		crystals.emitting = true

		_light = OmniLight3D.new()
		_light.light_color = Color(0.36, 0.92, 1.0, 1.0)
		_light.light_energy = 3.0
		_light.omni_range = 5.2
		add_child(_light)

	func _process(delta: float) -> void:
		_elapsed += delta
		var t: float = clampf(_elapsed / LIFETIME, 0.0, 1.0)
		var ease_out: float = 1.0 - pow(1.0 - t, 3.0)
		var fade: float = 1.0 - (t * t)
		if _halo != null:
			_halo.scale = Vector3.ONE * lerpf(0.12, 0.54, ease_out)
			_halo.rotate_z(delta * 4.0)
		if _halo_mat != null:
			_halo_mat.albedo_color = Color(0.65 * fade, 1.85 * fade, 2.35 * fade, 0.95 * fade)
		if _light != null:
			_light.light_energy = lerpf(3.0, 0.0, t)
		if _elapsed >= LIFETIME:
			queue_free()


class PyreImpactBurst extends Node3D:
	const LIFETIME: float = 0.85
	var _elapsed: float = 0.0
	var _ground_ring: MeshInstance3D = null
	var _radial_ring: MeshInstance3D = null
	var _ring_mat: StandardMaterial3D = null
	var _fireball: MeshInstance3D = null
	var _fireball_mat: ShaderMaterial = null
	var _light: OmniLight3D = null

	func setup(pyre_shader: Shader) -> void:
		# 1. Expanding scorched-gold ground + radial shockwave rings
		var torus: TorusMesh = TorusMesh.new()
		torus.inner_radius = 0.86
		torus.outer_radius = 1.0
		torus.rings = 28
		torus.ring_segments = 6

		_ring_mat = StandardMaterial3D.new()
		_ring_mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		_ring_mat.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
		_ring_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		_ring_mat.cull_mode = BaseMaterial3D.CULL_DISABLED
		_ring_mat.albedo_color = Color(2.1, 1.05, 0.24, 0.92)

		_ground_ring = MeshInstance3D.new()
		_ground_ring.mesh = torus
		_ground_ring.material_override = _ring_mat
		_ground_ring.scale = Vector3(0.20, 0.35, 0.20)
		add_child(_ground_ring)

		_radial_ring = MeshInstance3D.new()
		_radial_ring.mesh = torus
		_radial_ring.material_override = _ring_mat
		_radial_ring.rotation = Vector3(0.78, 0.55, 0.0)
		_radial_ring.scale = Vector3(0.20, 0.35, 0.20)
		add_child(_radial_ring)

		# 2. Dissolving incandescent fireball sphere
		var sphere: SphereMesh = SphereMesh.new()
		sphere.radius = 0.40
		sphere.height = 0.80
		sphere.radial_segments = 24
		sphere.rings = 14

		_fireball = MeshInstance3D.new()
		_fireball.mesh = sphere
		_fireball.scale = Vector3.ONE * 0.25
		if pyre_shader != null:
			_fireball_mat = ShaderMaterial.new()
			_fireball_mat.shader = pyre_shader
			_fireball_mat.set_shader_parameter(&"hdr_boost", 2.05)
			_fireball_mat.set_shader_parameter(&"flutter_amplitude", 0.036)
			_fireball_mat.set_shader_parameter(&"dissolve_amount", 0.0)
			_fireball.material_override = _fireball_mat
		add_child(_fireball)

		# 3. 55 radial flying ember sparks
		var embers: GPUParticles3D = GPUParticles3D.new()
		embers.amount = 55
		embers.lifetime = 0.72
		embers.one_shot = true
		embers.explosiveness = 0.96
		embers.visibility_aabb = AABB(Vector3(-8.0, -8.0, -8.0), Vector3(16.0, 16.0, 16.0))

		var pmat: ParticleProcessMaterial = ParticleProcessMaterial.new()
		pmat.particle_flag_align_y = true
		pmat.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_SPHERE
		pmat.emission_sphere_radius = 0.18
		pmat.spread = 180.0
		pmat.initial_velocity_min = 5.2
		pmat.initial_velocity_max = 11.8
		pmat.gravity = Vector3(0.0, -7.2, 0.0)
		pmat.damping_min = 2.2
		pmat.damping_max = 4.2
		pmat.scale_min = 0.65
		pmat.scale_max = 1.45

		var grad: Gradient = Gradient.new()
		grad.offsets = PackedFloat32Array([0.0, 0.45, 1.0])
		grad.colors = PackedColorArray([
			Color(1.0, 0.98, 0.78, 1.0),
			Color(1.0, 0.44, 0.08, 0.95),
			Color(0.62, 0.06, 0.01, 0.0),
		])
		var gtex: GradientTexture1D = GradientTexture1D.new()
		gtex.gradient = grad
		pmat.color_ramp = gtex

		var spark_mesh: SphereMesh = SphereMesh.new()
		spark_mesh.radius = 0.025
		spark_mesh.height = 0.14
		spark_mesh.radial_segments = 6
		spark_mesh.rings = 3

		var smat: StandardMaterial3D = StandardMaterial3D.new()
		smat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		smat.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
		smat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		smat.vertex_color_use_as_albedo = true
		smat.albedo_color = Color(2.2, 1.55, 0.85, 1.0)

		embers.process_material = pmat
		embers.draw_pass_1 = spark_mesh
		embers.material_override = smat
		add_child(embers)
		embers.emitting = true

		# 4. Bright warm OmniLight3D flash
		_light = OmniLight3D.new()
		_light.light_color = Color(1.0, 0.54, 0.14, 1.0)
		_light.light_energy = 5.2
		_light.omni_range = 8.5
		add_child(_light)

	func _process(delta: float) -> void:
		_elapsed += delta
		var t: float = clampf(_elapsed / LIFETIME, 0.0, 1.0)

		var ring_t: float = clampf(_elapsed / 0.48, 0.0, 1.0)
		var ring_ease: float = 1.0 - pow(1.0 - ring_t, 3.0)
		var ring_s: float = lerpf(0.20, 2.15, ring_ease)
		var ring_fade: float = 1.0 - (ring_t * ring_t)
		if _ground_ring != null:
			_ground_ring.scale = Vector3(ring_s, 0.35, ring_s)
		if _radial_ring != null:
			_radial_ring.scale = Vector3(ring_s * 0.82, 0.35, ring_s * 0.82)
		if _ring_mat != null:
			_ring_mat.albedo_color = Color(2.1 * ring_fade, 1.05 * ring_fade, 0.24 * ring_fade, 0.92 * ring_fade)

		if _fireball != null:
			var expand_t: float = clampf(_elapsed / 0.22, 0.0, 1.0)
			var fb_scale: float = lerpf(0.25, 1.15, 1.0 - pow(1.0 - expand_t, 3.0)) + t * 0.22
			_fireball.scale = Vector3.ONE * fb_scale
		if _fireball_mat != null:
			var dis_t: float = clampf((_elapsed - 0.14) / 0.56, 0.0, 1.0)
			_fireball_mat.set_shader_parameter(&"dissolve_amount", dis_t)
			if dis_t >= 0.99 and _fireball != null:
				_fireball.visible = false

		if _light != null:
			var light_t: float = clampf(_elapsed / 0.60, 0.0, 1.0)
			_light.light_energy = lerpf(5.2, 0.0, 1.0 - pow(1.0 - light_t, 2.2))

		if _elapsed >= LIFETIME:
			queue_free()


class FrostImpactBurst extends Node3D:
	const LIFETIME: float = 1.0
	var _elapsed: float = 0.0
	var _outer_ring: MeshInstance3D = null
	var _inner_ring: MeshInstance3D = null
	var _ring_mat: StandardMaterial3D = null
	var _light: OmniLight3D = null

	func setup(shard_mesh: ArrayMesh, soft_glow_tex: GradientTexture2D) -> void:
		# 1. Expanding crystalline hexagonal frost-ring burst
		var hex_ring: TorusMesh = TorusMesh.new()
		hex_ring.inner_radius = 0.87
		hex_ring.outer_radius = 1.0
		hex_ring.rings = 6
		hex_ring.ring_segments = 4

		_ring_mat = StandardMaterial3D.new()
		_ring_mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		_ring_mat.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
		_ring_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		_ring_mat.cull_mode = BaseMaterial3D.CULL_DISABLED
		_ring_mat.albedo_color = Color(0.55, 1.45, 1.95, 0.88)

		_outer_ring = MeshInstance3D.new()
		_outer_ring.mesh = hex_ring
		_outer_ring.material_override = _ring_mat
		_outer_ring.scale = Vector3(0.20, 0.35, 0.20)
		add_child(_outer_ring)

		_inner_ring = MeshInstance3D.new()
		_inner_ring.mesh = hex_ring
		_inner_ring.material_override = _ring_mat
		_inner_ring.rotation = Vector3(0.72, 0.52, 0.0)
		_inner_ring.scale = Vector3(0.18, 0.35, 0.18)
		add_child(_inner_ring)

		# 2. 45 faceted glittering ice shards spraying outward
		var shards: GPUParticles3D = GPUParticles3D.new()
		shards.amount = 45
		shards.lifetime = 0.85
		shards.one_shot = true
		shards.explosiveness = 0.96
		shards.visibility_aabb = AABB(Vector3(-8.0, -8.0, -8.0), Vector3(16.0, 16.0, 16.0))

		var shard_pmat: ParticleProcessMaterial = ParticleProcessMaterial.new()
		shard_pmat.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_SPHERE
		shard_pmat.emission_sphere_radius = 0.18
		shard_pmat.spread = 180.0
		shard_pmat.initial_velocity_min = 4.6
		shard_pmat.initial_velocity_max = 10.8
		shard_pmat.gravity = Vector3(0.0, -5.8, 0.0)
		shard_pmat.angular_velocity_min = -420.0
		shard_pmat.angular_velocity_max = 420.0
		shard_pmat.damping_min = 1.6
		shard_pmat.damping_max = 3.2
		shard_pmat.scale_min = 0.42
		shard_pmat.scale_max = 0.92

		var shard_grad: Gradient = Gradient.new()
		shard_grad.offsets = PackedFloat32Array([0.0, 0.55, 1.0])
		shard_grad.colors = PackedColorArray([
			Color(0.96, 0.99, 1.0, 1.0),
			Color(0.28, 0.86, 1.0, 0.95),
			Color(0.06, 0.38, 0.90, 0.0),
		])
		var shard_gtex: GradientTexture1D = GradientTexture1D.new()
		shard_gtex.gradient = shard_grad
		shard_pmat.color_ramp = shard_gtex

		var shard_mat: StandardMaterial3D = StandardMaterial3D.new()
		shard_mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		shard_mat.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
		shard_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		shard_mat.vertex_color_use_as_albedo = true
		shard_mat.albedo_color = Color(1.15, 1.95, 2.35, 1.0)

		shards.process_material = shard_pmat
		shards.draw_pass_1 = shard_mesh
		shards.material_override = shard_mat
		add_child(shards)
		shards.emitting = true

		# 3. Swirling frost mist cloud (soft radial billboard puffs)
		var mist: GPUParticles3D = GPUParticles3D.new()
		mist.amount = 24
		mist.lifetime = 0.88
		mist.one_shot = true
		mist.explosiveness = 0.85
		mist.visibility_aabb = AABB(Vector3(-8.0, -8.0, -8.0), Vector3(16.0, 16.0, 16.0))

		var mist_pmat: ParticleProcessMaterial = ParticleProcessMaterial.new()
		mist_pmat.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_SPHERE
		mist_pmat.emission_sphere_radius = 0.28
		mist_pmat.spread = 180.0
		mist_pmat.initial_velocity_min = 1.4
		mist_pmat.initial_velocity_max = 3.6
		mist_pmat.tangential_accel_min = 1.5
		mist_pmat.tangential_accel_max = 3.0
		mist_pmat.damping_min = 2.0
		mist_pmat.damping_max = 3.6
		mist_pmat.gravity = Vector3(0.0, 0.35, 0.0)
		mist_pmat.scale_min = 0.9
		mist_pmat.scale_max = 1.8

		var mist_grad: Gradient = Gradient.new()
		mist_grad.offsets = PackedFloat32Array([0.0, 0.5, 1.0])
		mist_grad.colors = PackedColorArray([
			Color(0.65, 0.94, 1.0, 0.24),
			Color(0.24, 0.78, 0.98, 0.14),
			Color(0.08, 0.42, 0.88, 0.0),
		])
		var mist_gtex: GradientTexture1D = GradientTexture1D.new()
		mist_gtex.gradient = mist_grad
		mist_pmat.color_ramp = mist_gtex

		var mist_quad: QuadMesh = QuadMesh.new()
		mist_quad.size = Vector2(0.85, 0.85)

		var mist_mat: StandardMaterial3D = StandardMaterial3D.new()
		mist_mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		mist_mat.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
		mist_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		mist_mat.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
		mist_mat.billboard_keep_scale = true
		mist_mat.vertex_color_use_as_albedo = true
		mist_mat.albedo_color = Color(0.65, 1.0, 1.2, 1.0)
		mist_mat.albedo_texture = soft_glow_tex

		mist.process_material = mist_pmat
		mist.draw_pass_1 = mist_quad
		mist.material_override = mist_mat
		add_child(mist)
		mist.emitting = true

		# 4. Cold crystalline OmniLight3D flash
		_light = OmniLight3D.new()
		_light.light_color = Color(0.38, 0.92, 1.0, 1.0)
		_light.light_energy = 3.6
		_light.omni_range = 8.0
		add_child(_light)

	func _process(delta: float) -> void:
		_elapsed += delta
		var ring_t: float = clampf(_elapsed / 0.52, 0.0, 1.0)
		var ring_ease: float = 1.0 - pow(1.0 - ring_t, 3.0)
		var s: float = lerpf(0.20, 2.25, ring_ease)
		var ring_fade: float = 1.0 - (ring_t * ring_t)
		if _outer_ring != null:
			_outer_ring.scale = Vector3(s, 0.35, s)
			_outer_ring.rotate_y(delta * 2.5)
		if _inner_ring != null:
			_inner_ring.scale = Vector3(s * 0.82, 0.35, s * 0.82)
			_inner_ring.rotate_z(-delta * 3.2)
		if _ring_mat != null:
			_ring_mat.albedo_color = Color(0.55 * ring_fade, 1.45 * ring_fade, 1.95 * ring_fade, 0.88 * ring_fade)

		if _light != null:
			var light_t: float = clampf(_elapsed / 0.65, 0.0, 1.0)
			_light.light_energy = lerpf(3.6, 0.0, 1.0 - pow(1.0 - light_t, 2.2))

		if _elapsed >= LIFETIME:
			queue_free()
