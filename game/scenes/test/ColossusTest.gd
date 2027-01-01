extends "res://scenes/test/BossTest.gd"
## Foundry Colossus arena: same controls as BossTest. Hit the glowing orange weak points
## (shoulder pipes from the air, knees on the ground) for double damage.

func _make_boss() -> BossBase:
	return FoundryColossus.new()

func _boss_position() -> Vector3:
	return Vector3(0, 0.2, -18)
