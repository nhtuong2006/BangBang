import math

import pygame
import pytest

import main
from command import Command
from conftest import Keys
from enemy import EnemyTank, KamikazeEnemy, SniperEnemy
from settings import *

ALL_TYPES = [EnemyTank, SniperEnemy, KamikazeEnemy]


def body_rect(enemy):
    half = enemy.size // 2
    return pygame.Rect(enemy.x - half, enemy.y - half, enemy.size, enemy.size)


@pytest.fixture
def spawned(game):
    game.walls = main.create_walls()
    for _ in range(400):
        game.spawn_enemy()
    return game


def test_spawned_enemies_do_not_touch_walls(spawned):
    stuck = [e for e in spawned.enemies if any(body_rect(e).colliderect(w.rect) for w in spawned.walls)]
    assert stuck == []


def test_spawned_enemies_are_fully_inside_map(spawned):
    game_map = pygame.Rect(0, 0, MAP_WIDTH, MAP_HEIGHT)
    assert all(game_map.contains(body_rect(e)) for e in spawned.enemies)


def test_spawned_enemies_keep_distance_from_player(spawned):
    p = spawned.player
    assert min(math.hypot(e.x - p.x, e.y - p.y) for e in spawned.enemies) >= 500


def test_all_enemy_types_can_spawn(spawned):
    assert {type(e) for e in spawned.enemies} == set(ALL_TYPES)


@pytest.mark.parametrize("enemy_type", ALL_TYPES)
@pytest.mark.parametrize("angle_deg", [45, 225])
def test_enemy_cannot_leave_map(screen, enemy_type, angle_deg):
    half = enemy_type.SIZE // 2
    enemy = enemy_type(*((half + 5, half + 5) if angle_deg == 225 else (MAP_WIDTH - half - 5, MAP_HEIGHT - half - 5)))
    command = Command(math.cos(math.radians(angle_deg)), math.sin(math.radians(angle_deg)))
    for _ in range(50):
        enemy.move(command, [], [])
    assert half <= enemy.x <= MAP_WIDTH - half
    assert half <= enemy.y <= MAP_HEIGHT - half


def test_sniper_stops_near_player_but_normal_tank_keeps_coming(game):
    x = game.player.x - 520
    sniper, tank = SniperEnemy(x, 1000), EnemyTank(x, 1300)
    game.enemies = [sniper, tank]
    for _ in range(60):
        game.update(Keys(), 16)
    nearest, farthest = SNIPER_KEEP_DISTANCE
    assert nearest - 5 <= math.hypot(sniper.x - game.player.x, sniper.y - game.player.y) <= farthest + 5
    assert tank.x > x
