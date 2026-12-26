import math

import pygame
import pytest

import main
from assets import load_image
from bullet import Bullet, HomingBullet, SniperBullet
from command import Command
from enemy import EnemyTank, SniperEnemy
from settings import *
from tank import Tank
from wall import Wall, arrange_bricks

TANKS = [Tank, EnemyTank, SniperEnemy]


def draw_on_blank(draw):
    surface = pygame.Surface((400, 400), pygame.SRCALPHA)
    draw(surface)
    return surface


@pytest.mark.parametrize("tank_type", TANKS)
def test_turret_keeps_original_proportions(screen, tank_type):
    width, height = tank_type(0, 0).turret_sprite.image.get_size()
    assert width == height  # ảnh gốc 256x256


@pytest.mark.parametrize("tank_type", TANKS)
@pytest.mark.parametrize("body_angle", [-90, 0, 37, 90, 200])
def test_turret_pivot_sits_on_the_black_hole(screen, tank_type, body_angle):
    tank = tank_type(200, 200)
    tank.body_angle = body_angle
    surface = draw_on_blank(lambda s: tank.draw_body(s, 200, 200))
    x, y = tank.get_turret_pivot()
    for dx, dy in [(0, 0), (3, 0), (-3, 0), (0, 3), (0, -3)]:
        r, g, b, a = surface.get_at((round(x + dx), round(y + dy)))
        assert a > 200 and max(r, g, b) < 60


@pytest.mark.parametrize("tank_type", TANKS)
@pytest.mark.parametrize("aim_deg", [0, 50, 133, 270])
def test_bullet_leaves_from_the_visible_muzzle(screen, monkeypatch, tank_type, aim_deg):
    tank = tank_type(200, 200)
    monkeypatch.setattr(tank.turret_sprite, "draw_shadow", lambda *args: None)  # chỉ đo nòng súng
    tank.body_angle = 20
    tank.angle_rad = math.radians(aim_deg)
    surface = draw_on_blank(lambda s: tank.draw_turret(s, 200, 200))
    x, y = tank.get_muzzle([])
    cos, sin = math.cos(tank.angle_rad), math.sin(tank.angle_rad)
    assert surface.get_at((round(x - cos * 4), round(y - sin * 4)))[3] > 150  # ngay trong nòng
    assert surface.get_at((round(x + cos * 4), round(y + sin * 4)))[3] < 50   # ngay ngoài nòng


@pytest.mark.parametrize("body_angle", range(0, 360, 45))
@pytest.mark.parametrize("tank_type", TANKS)
def test_muzzle_never_starts_in_or_behind_wall(screen, tank_type, body_angle):
    half = tank_type.SIZE // 2
    walls = [Wall(1000 + half, 500, 10, 1000), Wall(990 - half, 500, 10, 1000)]
    tank = tank_type(1000, 1000)
    tank.body_angle = body_angle
    for aim in range(0, 360, 15):
        tank.angle_rad = math.radians(aim)
        x, _ = tank.get_muzzle(walls)
        assert 1000 - half + BULLET_RADIUS - 1 < x < 1000 + half - BULLET_RADIUS + 1  # Rect làm tròn dưới 1px


@pytest.mark.parametrize("bullet_type, length", [(Bullet, 36), (HomingBullet, 40), (SniperBullet, 64)])
def test_bullet_image_is_cropped_and_keeps_proportions(screen, bullet_type, length):
    original = load_image(bullet_type.IMAGE).get_bounding_rect()
    width, height = bullet_type(0, 0, 0).sprite.image.get_size()
    assert width == length
    assert height == pytest.approx(length * original.height / original.width, abs=1)
    assert bullet_type(0, 0, 0).radius == BULLET_RADIUS


def test_rotated_images_are_reused(screen, monkeypatch):
    tank = EnemyTank(200, 200)
    surface = pygame.Surface((400, 400))
    tank.draw(surface, 0, 0)
    monkeypatch.setattr(pygame.transform, "rotozoom", None)  # gọi lại sẽ lỗi
    EnemyTank(200, 200).draw(surface, 0, 0)


# --- Tường ---

def test_bricks_cover_all_walls_without_overlapping(screen):
    walls = main.create_walls()
    bricks = [b for group in arrange_bricks([w.rect for w in walls]) for b in group]
    for i, brick in enumerate(bricks):
        assert brick.collidelist(bricks[i + 1:]) == -1
    for wall in walls:
        for x in range(wall.rect.left + 5, wall.rect.right, 10):
            for y in range(wall.rect.top + 5, wall.rect.bottom, 10):
                assert any(b.collidepoint(x, y) for b in bricks)


def test_bricks_are_never_squashed_too_much(screen):
    for group in arrange_bricks([w.rect for w in main.create_walls()]):
        for brick in group:
            assert 0.6 <= brick.width / brick.height <= 1.6


def test_short_wall_gets_whole_bricks():
    group, = arrange_bricks([pygame.Rect(0, 0, 200, 80)])
    assert [tuple(b) for b in group] == [(0, 0, 100, 80), (100, 0, 100, 80)]
