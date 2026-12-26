import pygame
import pytest

from command import Command
from conftest import Keys
from effects import rotate_body, turn_towards
from enemy import EnemyTank
from settings import BODY_TURN_SPEED
from tank import Tank


def test_body_turns_gradually_then_faces_movement(screen):
    tank = Tank(1000, 1000)
    assert tank.body_angle == -90  # ảnh gốc hướng lên
    tank.move(Keys(pygame.K_d), [], [])
    assert tank.body_angle == -90 + BODY_TURN_SPEED
    for _ in range(60):
        tank.move(Keys(pygame.K_d), [], [])
    assert tank.body_angle == pytest.approx(0)


def test_body_keeps_direction_when_stopped(screen):
    tank = Tank(1000, 1000)
    for _ in range(60):
        tank.move(Keys(pygame.K_d), [], [])
    tank.move(Keys(), [], [])
    assert tank.body_angle == pytest.approx(0)


def test_enemy_body_faces_movement(screen):
    enemy = EnemyTank(1000, 1000)
    for _ in range(60):
        enemy.move(Command(0, 1), [], [])
    assert enemy.body_angle % 360 == pytest.approx(90)


@pytest.mark.parametrize("current, target, expected", [
    (170, -170, 180), (-170, 170, -180), (0, 3, 3), (0, 90, 10), (0, -90, -10),
])
def test_turn_takes_shortest_way(current, target, expected):
    assert turn_towards(current, target, 10) % 360 == pytest.approx(expected % 360)


@pytest.mark.parametrize("angle, front", [
    (-90, (20, 2)), (0, (37, 20)), (90, (20, 37)), (180, (2, 20)),
])
def test_front_of_image_points_along_angle(screen, angle, front):
    image = pygame.Surface((40, 40), pygame.SRCALPHA)
    image.fill((0, 0, 255))
    image.fill((255, 0, 0), (0, 0, 40, 8))  # đầu xe nằm ở cạnh trên như ảnh gốc
    assert rotate_body(image, angle).get_at(front)[:3] == (255, 0, 0)
