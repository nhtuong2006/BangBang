import math

import pytest

from conftest import Keys
from enemy import EnemyTank, SniperEnemy
from settings import *
from tank import Tank
from wall import Wall


def test_holding_mouse_fires_at_cooldown_rate(game):
    game.player.angle_rad = 0
    fired = 0
    for _ in range(NORMAL_SHOOT_COOLDOWN * 3 // 10):  # 3 lần hồi chiêu, mỗi khung hình 10ms
        before = len(game.player_bullets)
        game.update(Keys(), 10, firing=True)
        fired += len(game.player_bullets) - before
    assert fired == 3


def test_not_holding_mouse_does_not_fire(game):
    game.update(Keys(), 16, firing=False)
    assert game.player_bullets == []


@pytest.mark.parametrize("angle_deg", [0, 60, 135, 270])
def test_player_bullet_starts_at_muzzle(screen, angle_deg):
    tank = Tank(1000, 1000)
    tank.angle_rad = math.radians(angle_deg)
    muzzle = PLAYER_SIZE * PLAYER_TURRET_LENGTH / 2
    for bullet in [tank.shoot(), tank.shoot_homing(), *tank.shoot_spread()]:
        assert bullet.x == pytest.approx(1000 + math.cos(tank.angle_rad) * muzzle)
        assert bullet.y == pytest.approx(1000 + math.sin(tank.angle_rad) * muzzle)


@pytest.mark.parametrize("enemy_type, muzzle", [
    (EnemyTank, ENEMY_SIZE * ENEMY_TURRET_LENGTH / 2),
    (SniperEnemy, SNIPER_SIZE * SNIPER_TURRET_LENGTH / 2),
])
def test_enemy_bullet_starts_at_muzzle(screen, enemy_type, muzzle):
    enemy = enemy_type(1000, 1000)
    enemy.last_shot_time = float("-inf")
    assert enemy.shoot(1400, 1000, False).x == pytest.approx(1000 + muzzle)


@pytest.mark.parametrize("wall_thickness", [10, 80])
@pytest.mark.parametrize("angle_deg", range(-80, 81, 20))
def test_bullet_never_passes_wall_touching_the_tank(game, angle_deg, wall_thickness):
    wall = Wall(1040, 0, wall_thickness, MAP_HEIGHT)
    game.walls = [wall]
    # Địch đứng ngay sau tường: nếu đạn lọt qua thì sẽ mất máu
    target = EnemyTank(wall.rect.right + 50, 1000)
    target.speed = 0
    game.enemies = [target]
    game.player.angle_rad = math.radians(angle_deg)
    game.update(Keys(), 16, firing=True)
    for _ in range(300):
        assert all(b.x < wall.rect.left for b in game.player_bullets)
        game.update(Keys(), 0)
    assert game.player_bullets == []
    assert target.hp == target.max_hp


def test_enemy_bullet_does_not_start_inside_wall(screen):
    wall = Wall(1050, 0, 80, MAP_HEIGHT)
    enemy = EnemyTank(1000, 1000)
    enemy.last_shot_time = float("-inf")
    bullet = enemy.shoot(1400, 1000, False, [wall])
    assert bullet.x + bullet.radius <= wall.rect.left


@pytest.mark.parametrize("gap", [0, 1, 30])
@pytest.mark.parametrize("enemy_type", [EnemyTank, SniperEnemy])
def test_enemy_on_top_of_player_still_hits(game, enemy_type, gap):
    enemy = enemy_type(game.player.x + gap, game.player.y)
    enemy.last_shot_time = float("-inf")
    game.enemies.append(enemy)
    game.update(Keys(), 16)
    assert game.player.hp < PLAYER_MAX_HP
