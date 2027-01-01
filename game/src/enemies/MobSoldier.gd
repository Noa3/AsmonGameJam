class_name MobSoldier
extends CharacterBody3D
## Tier 0 mob (GDD §7.2), 1.8 m, 50 AP. States: IDLE, MOVE, ATTACK, STAGGER, DEAD.
## Placeholder steering straight at the target; NavigationAgent3D comes with the
## Valley navmesh (Task 3.1). take_damage() is the interface MechCombat calls.

enum State { IDLE, MOVE, ATTACK, STAGGER, DEAD }

signal died(mob: MobSoldier)

const HEIGHT := 1.8

@export var max_ap: int = 50
@export var move_speed: float = 4.0
@export var aggro_range: float = 60.0
@export var attack_range: float = 1.8
@export var attack_damage: int = 5
@export var attack_cooldown: float = 1.2
@export var passive: bool = false   ## FTUE: first 90 s enemies do not attack

## Optional: set by the mission (Valley navmesh). Null = straight-line steering.
var nav_agent: NavigationAgent3D

var ap: int
var _burn_carry: float = 0.0
var burn_time: float = 0.0
var burn_dps: float = 0.0
var has_shield: bool = false   ## absorbs most damage until a Bastion heavy attack strips it
var state: State = State.IDLE
var target: Node3D
var _state_time: float = 0.0
var _attack_timer: float = 0.0

func _ready() -> void:
	ap = max_ap
	add_to_group(&"enemy")
	var col := CollisionShape3D.new()
	var shape := CapsuleShape3D.new()
	shape.radius = 0.35
	shape.height = HEIGHT
	col.shape = shape
	col.position.y = HEIGHT * 0.5
	add_child(col)
	if not EnemyModels.attach(self, max_ap > 100, get_instance_id()):
		var mi := MeshInstance3D.new()
		var cm := CapsuleMesh.new()
		cm.radius = 0.35
		cm.height = HEIGHT
		mi.mesh = cm
		var mat := StandardMaterial3D.new()
		mat.albedo_color = Color(0.5, 0.15, 0.15)
		mi.material_override = mat
		mi.position.y = HEIGHT * 0.5
		add_child(mi)

func _physics_process(delta: float) -> void:
	if state == State.DEAD:
		return
	if burn_time > 0.0:
		burn_time -= delta
		_burn_carry += burn_dps * delta
		if _burn_carry >= 1.0:
			var whole := floorf(_burn_carry)
			_burn_carry -= whole
			take_damage(whole, global_position, false)
			if state == State.DEAD:
				return
	_state_time += delta
	_attack_timer = maxf(0.0, _attack_timer - delta)
	if target == null or not is_instance_valid(target):
		target = get_tree().get_first_node_in_group(&"player") as Node3D
	var to_target := Vector3.ZERO
	if target != null:
		to_target = target.global_position - global_position
		to_target.y = 0.0
	var dist := to_target.length()
	match state:
		State.IDLE:
			velocity.x = 0.0
			velocity.z = 0.0
			if target != null and dist < aggro_range:
				_set_state(State.MOVE)
		State.MOVE:
			if dist <= attack_range and not passive:
				_set_state(State.ATTACK)
			elif dist > aggro_range * 1.5:
				_set_state(State.IDLE)
			elif dist > 1.0:
				var dir := to_target / dist
				if nav_agent != null and target != null:
					nav_agent.target_position = target.global_position
					var nxt := nav_agent.get_next_path_position() - global_position
					nxt.y = 0.0
					if nxt.length() > 0.2:
						dir = nxt.normalized()
				velocity.x = dir.x * move_speed
				velocity.z = dir.z * move_speed
				rotation.y = atan2(-dir.x, -dir.z)
		State.ATTACK:
			velocity.x = 0.0
			velocity.z = 0.0
			if _attack_timer <= 0.0 and _state_time >= 0.3:
				_attack_timer = attack_cooldown
				if target != null and target.has_method(&"take_damage") and dist <= attack_range + 0.5:
					target.take_damage(attack_damage, global_position)
			if dist > attack_range + 0.5 or _state_time > 0.8:
				_set_state(State.MOVE)
		State.STAGGER:
			velocity.x = move_toward(velocity.x, 0.0, 20.0 * delta)
			velocity.z = move_toward(velocity.z, 0.0, 20.0 * delta)
			if _state_time >= 0.4:
				_set_state(State.MOVE)
	velocity.y = velocity.y - 24.0 * delta if not is_on_floor() else -0.5
	move_and_slide()

func _set_state(s: State) -> void:
	state = s
	_state_time = 0.0

## Returns true if this hit killed the mob.
func take_damage(amount: float, from_position: Vector3 = Vector3.ZERO, stagger: bool = true) -> bool:
	if state == State.DEAD:
		return false
	if has_shield:
		amount *= 0.3
	ap -= int(round(amount))
	if ap <= 0:
		ap = 0
		_set_state(State.DEAD)
		velocity = Vector3.ZERO
		remove_from_group(&"enemy")
		var gs := get_node_or_null("/root/GameState")
		if gs != null:
			gs.add_ko()
		died.emit(self)
		get_tree().create_timer(0.8).timeout.connect(queue_free)
		return true
	if stagger:
		_set_state(State.STAGGER)
		var away := global_position - from_position
		away.y = 0.0
		if away.length() > 0.01:
			var kb := away.normalized() * 6.0
			velocity.x = kb.x
			velocity.z = kb.z
	return false

## Falke hook: drag this mob toward a point.
func pull_toward(point: Vector3, speed: float = 18.0) -> void:
	if state == State.DEAD:
		return
	var dir := point - global_position
	dir.y = 0.0
	if dir.length() > 0.01:
		dir = dir.normalized() * speed
		velocity.x = dir.x
		velocity.z = dir.z
	_set_state(State.STAGGER)

## Boss part "Glutklinge": set on fire for a few seconds.
func ignite(seconds: float, dps: float) -> void:
	burn_time = maxf(burn_time, seconds)
	burn_dps = dps

## Boss part "Hammerschlag": knocked flat, then gets up (stagger).
func knock_down(from_position: Vector3, speed: float) -> void:
	if state == State.DEAD:
		return
	var away := global_position - from_position
	away.y = 0.0
	if away.length() > 0.01:
		var kb := away.normalized() * speed
		velocity.x = kb.x
		velocity.z = kb.z
	velocity.y = 4.0
	_set_state(State.STAGGER)
