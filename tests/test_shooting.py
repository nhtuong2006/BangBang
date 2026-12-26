import math

import pytest

from command import Command
from conftest import Keys
from enemy import EnemyTank, SniperEnemy
from game_clock import game_clock
from settings import *
from tank import Tank
from wall import Wall


def test_holding_mouse_fires_at_cooldown_rate(game):
    game.player.angle_rad = 0
    fired = 0
    for _ in range(NORMAL_SHOOT_COOLDOWN * 3 // 10):  # 3 lần hồi chiêu, mỗi khung hình 10ms
        before = len(game.player_bullets)
        game.update(Keys(firing=True), 10)
        fired += len(game.player_bullets) - before
    assert fired == 3


def test_not_holding_mouse_does_not_fire(game):
    game.update(Keys(firing=False), 16)
    assert game.player_bullets == []


@pytest.mark.parametrize("angle_deg", [0, 60, 135, 270])
def test_player_bullet_starts_at_muzzle(screen, angle_deg):
    tank = Tank(1000, 1000)
    tank.angle_rad = math.radians(angle_deg)
    muzzle = 159 / 256 * 1.12 * PLAYER_SIZE # Trục tới đầu nòng đo trên ảnh gốc
    pivot_y = 1000 + 46 / 256 * PLAYER_SIZE # Thân hướng lên nên lỗ đặt tháp pháo nằm phía dưới tâm
    for bullet in [tank.shoot(), tank.shoot_homing(), *tank.shoot_spread()]:
        assert bullet.x == pytest.approx(1000 + math.cos(tank.angle_rad) * muzzle)
        assert bullet.y == pytest.approx(pivot_y + math.sin(tank.angle_rad) * muzzle)


@pytest.mark.parametrize("enemy_type, muzzle", [
    (EnemyTank, 159 / 256 * 1.12 * ENEMY_SIZE),
    (SniperEnemy, 159 / 256 * 1.3 * SNIPER_SIZE),
])
def test_enemy_bullet_starts_at_muzzle(screen, enemy_type, muzzle):
    enemy = enemy_type(1000, 1000)
    enemy.last_shot_time = float("-inf")
    fire = Command(aim=0, fire=True)
    bullets = enemy.update(fire, [], [])
    if enemy_type is SniperEnemy: # Phải hiện tia ngắm trước khi bắn
        assert bullets == []
        game_clock.tick(SNIPER_AIM_TIME)
        bullets = enemy.update(fire, [], [])
    assert bullets[0].x == pytest.approx(1000 + muzzle)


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
    game.update(Keys(firing=True), 16)
    for _ in range(300):
        assert all(b.x < wall.rect.left for b in game.player_bullets)
        game.update(Keys(), 0)
    assert game.player_bullets == []
    assert target.hp == target.max_hp


def test_enemy_bullet_does_not_start_inside_wall(screen):
    wall = Wall(1050, 0, 80, MAP_HEIGHT)
    enemy = EnemyTank(1000, 1000)
    enemy.last_shot_time = float("-inf")
    bullet = enemy.update(Command(aim=0, fire=True), [wall], [])[0]
    assert bullet.x + bullet.radius <= wall.rect.left


@pytest.mark.parametrize("gap", [0, 1, 30])
@pytest.mark.parametrize("enemy_type", [EnemyTank, SniperEnemy])
def test_enemy_on_top_of_player_still_hits(game, enemy_type, gap):
    enemy = enemy_type(game.player.x + gap, game.player.y)
    enemy.last_shot_time = float("-inf")
    enemy.speed = 0 # Đứng yên đè lên người chơi
    game.enemies.append(enemy)
    for _ in range(100): # Đủ cho thời gian phản xạ và tia ngắm
        game.update(Keys(), 16)
    assert game.player.hp < PLAYER_MAX_HP
