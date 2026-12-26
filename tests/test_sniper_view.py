"""Địch chỉ được bắn khi thân xe nằm trọn trong khung nhìn của người chơi."""
import math

import pygame
import pytest

from ai import ATTACK, CHASE, is_in_view
from enemy import EnemyTank, SniperEnemy
from settings import *
from test_ai import add_bot, arena, distance, run
from test_enemy_types import run_until


def view(game):
    return pygame.Rect(*game.get_camera(), WIDTH, HEIGHT)


def ready(game, enemy_type, dx, dy):
    bot = add_bot(game, enemy_type, dx, dy)
    bot.last_shot_time = float("-inf")
    return bot


@pytest.mark.parametrize("dx, dy", [(0, 420), (0, -420), (560, 0), (-560, 0), (480, 370)])
def test_sniper_outside_the_view_comes_closer_before_locking(arena, dx, dy):
    sniper = ready(arena, SniperEnemy, dx, dy)
    run(arena, 16)
    assert sniper.controller.state == CHASE and sniper.locked_angle is None
    start = distance(sniper, arena.player)
    run_until(arena, lambda: sniper.locked_angle is not None)
    assert distance(sniper, arena.player) < start
    assert view(arena).contains(sniper.get_rect())


@pytest.mark.parametrize("enemy_type", [EnemyTank, SniperEnemy])
def test_no_shot_ever_starts_outside_the_view(arena, enemy_type):
    """Địch ở mọi hướng, người chơi chạy qua lại liên tục."""
    for i in range(8):
        angle = math.pi * i / 4
        ready(arena, enemy_type, round(620 * math.cos(angle)), round(480 * math.sin(angle)))
    shots, frame = [], [0]
    while frame[0] < 1500:
        before, area = set(map(id, arena.enemy_bullets)), view(arena)
        run(arena, 16)
        shots += [area.collidepoint(b.x - b.dx, b.y - b.dy) for b in arena.enemy_bullets if id(b) not in before]
        arena.player.x += 2 if frame[0] // 150 % 2 else -2
        frame[0] += 1
    assert len(shots) > 10 and all(shots)


def test_lock_is_cancelled_when_sniper_leaves_the_view(arena):
    sniper = ready(arena, SniperEnemy, 0, 330)
    run_until(arena, lambda: sniper.locked_angle is not None)
    arena.player.y -= 60  # màn hình trượt lên, xe bắn tỉa ló một nửa ra ngoài
    run(arena, 32)
    assert sniper.locked_angle is None and arena.enemy_bullets == []


def test_preferred_distance_fits_in_the_view_in_every_direction():
    limit = min(WIDTH, HEIGHT) / 2 - SNIPER_SIZE / 2
    assert SNIPER_KEEP_DISTANCE[1] < limit


def test_in_view_needs_the_whole_body(screen):
    tank = SniperEnemy(40, 40)
    assert is_in_view(tank, pygame.Rect(0, 0, 500, 500))
    tank.x = 39
    assert not is_in_view(tank, pygame.Rect(0, 0, 500, 500))


def test_damage_number_is_above_the_health_bar(game):
    game.damage_player(10)
    popup, = game.fx.popups
    bar_top = game.player.y - game.player.size / 2 - HP_BAR_OFFSET
    assert popup.y + 12 <= bar_top
