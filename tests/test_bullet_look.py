"""Đạn của người chơi và của địch phải khác nhau cả màu lẫn hình."""
import colorsys

import pygame
import pytest

from bullet import Bullet, EnemyBullet, HomingBullet, SniperBullet
from command import Command
from enemy import EnemyTank
from settings import *

PLAYER_BULLETS, ENEMY_BULLETS = [Bullet, HomingBullet], [EnemyBullet, SniperBullet]


def picture(bullet_type):
    surface = pygame.Surface((120, 120), pygame.SRCALPHA)
    bullet_type(60, 60, 0).draw(surface, 0, 0)
    return surface


def is_red(color):
    hue, _, _ = colorsys.rgb_to_hsv(*[c / 255 for c in color[:3]])
    return hue < 0.03 or hue > 0.88


@pytest.mark.parametrize("bullet_type", PLAYER_BULLETS + ENEMY_BULLETS)
def test_only_enemy_bullets_and_glows_are_red(screen, bullet_type):
    image = picture(bullet_type)
    average = pygame.transform.average_color(image, image.get_bounding_rect(), consider_alpha=True)
    assert is_red(average) == (bullet_type in ENEMY_BULLETS)
    assert is_red(bullet_type.GLOW[1]) == (bullet_type in ENEMY_BULLETS)


def dark_edge_ratio(bullet_type):
    """Tỉ lệ điểm tối trong hình khi bỏ hết màu: đạn địch có viền tối, đạn mình thì không."""
    image = picture(bullet_type)
    values = [sum(image.get_at((x, y))[:3]) / 3 for x in range(120) for y in range(120) if image.get_at((x, y))[3] > 200]
    return sum(v < 75 for v in values) / len(values)


def test_shapes_differ_without_color(screen):
    assert max(map(dark_edge_ratio, PLAYER_BULLETS)) < 0.12
    assert min(map(dark_edge_ratio, ENEMY_BULLETS)) > 0.2


def test_enemy_fires_enemy_bullets_with_the_same_physics(game):
    enemy = EnemyTank(1300, 1000)
    enemy.last_shot_time = float("-inf")
    bullet, = enemy.fire(Command(fire=True), [])
    normal = Bullet(bullet.x, bullet.y, enemy.angle_rad)
    assert type(bullet) is EnemyBullet
    assert (bullet.radius, bullet.speed, bullet.dx, bullet.dy) == (normal.radius, normal.speed, normal.dx, normal.dy)


def test_ring_marks_the_player(game):
    game.draw()
    camera_x, camera_y = game.get_camera()
    x, y = round(game.player.x - camera_x + PLAYER_RING_RADIUS), round(game.player.y - camera_y)
    ring = max(sum(game.screen.get_at((x + i, y))[:3]) for i in range(-3, 4))
    outside = sum(game.screen.get_at((x + 14, y))[:3])
    assert ring > outside + 90
