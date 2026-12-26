import math

import pygame
import pytest

from conftest import Keys
from settings import *
from tank import Tank
from wall import Wall


def distance_after_one_frame(tank, *keys):
    x, y = tank.x, tank.y
    tank.move(Keys(*keys), [], [])
    return math.hypot(tank.x - x, tank.y - y)


@pytest.mark.parametrize("keys", [
    (pygame.K_d,), (pygame.K_w,),
    (pygame.K_d, pygame.K_s), (pygame.K_a, pygame.K_w),
])
def test_speed_is_the_same_in_every_direction(screen, keys):
    assert distance_after_one_frame(Tank(1000, 1000), *keys) == pytest.approx(PLAYER_SPEED)


def test_diagonal_dash_is_not_faster_than_straight_dash(screen):
    moved = distance_after_one_frame(Tank(1000, 1000), pygame.K_SPACE, pygame.K_d, pygame.K_s)
    assert moved == pytest.approx(PLAYER_SPEED * DASH_SPEED_MULTIPLIER)


def test_opposite_keys_cancel_out(screen):
    assert distance_after_one_frame(Tank(1000, 1000), pygame.K_a, pygame.K_d) == 0


def test_diagonal_movement_slides_along_wall(screen):
    tank = Tank(1000, 1000)
    wall = Wall(1040, 0, 80, 1800)
    for _ in range(20):
        tank.move(Keys(pygame.K_d, pygame.K_s), [wall], [])
    assert tank.x + tank.size // 2 <= wall.rect.left + 1
    assert tank.y > 1020
