import math
import random

import pygame
import pytest

import main
from command import Command
from enemy import EnemyTank
from pathfinding import NavMap
from settings import *
from wall import Wall


def boxes_along(points, size, step=4):
    """Thân xe tại mọi vị trí dọc theo đường gấp khúc."""
    for (x1, y1), (x2, y2) in zip(points, points[1:]):
        n = max(1, int(math.hypot(x2 - x1, y2 - y1) // step))
        for i in range(n + 1):
            x, y = x1 + (x2 - x1) * i / n, y1 + (y2 - y1) * i / n
            yield pygame.Rect(x - size // 2, y - size // 2, size, size)


@pytest.mark.parametrize("size", [ENEMY_SIZE, SNIPER_SIZE])
def test_path_goes_around_wall(screen, size):
    wall = Wall(1000, 400, 80, 800)
    grid = NavMap([wall]).grid(size)
    path = grid.find_path((800, 800), (1300, 800))
    assert math.dist(path[-1], (1300, 800)) <= GRID_SIZE
    assert not any(box.colliderect(wall.rect) for box in boxes_along(path, size))


@pytest.mark.parametrize("size", [ENEMY_SIZE, SNIPER_SIZE])
def test_paths_on_real_map_never_clip_walls_or_edges(screen, size):
    walls = main.create_walls()
    grid = NavMap(walls).grid(size)
    rng = random.Random(1)
    game_map = pygame.Rect(0, 0, MAP_WIDTH, MAP_HEIGHT)
    for _ in range(100):
        path = grid.find_path(grid.random_point(rng), grid.random_point(rng))
        assert path
        for box in boxes_along(path, size):
            assert game_map.contains(box)
            assert box.collidelist([w.rect for w in walls]) == -1


def test_unreachable_goal_returns_none(screen):
    grid = NavMap([Wall(1000, 0, 80, MAP_HEIGHT)]).grid(ENEMY_SIZE)
    assert grid.find_path((500, 500), (1500, 500)) is None


def test_goal_inside_wall_uses_nearest_free_place(screen):
    grid = NavMap([Wall(1000, 400, 80, 800)]).grid(ENEMY_SIZE)
    path = grid.find_path((800, 800), (1010, 800))
    assert math.dist(path[-1], (1010, 800)) < 120


def test_line_is_only_clear_when_whole_body_fits(screen):
    nav = NavMap([Wall(1000, 850, 80, 80)])
    # Tâm xe đi cách mép tường 45px: xe 80 lọt, xe 100 quệt vào
    assert nav.grid(80).is_line_clear((800, 805), (1300, 805))
    assert not nav.grid(100).is_line_clear((800, 805), (1300, 805))


def test_overlapping_enemies_are_pushed_apart(game):
    game.enemies = [EnemyTank(300, 300), EnemyTank(300, 300), EnemyTank(310, 300)]
    for _ in range(200):
        game.separate_enemies()
    a, b, c = [(e.x, e.y) for e in game.enemies]
    assert min(math.dist(a, b), math.dist(b, c), math.dist(a, c)) > ENEMY_SIZE * 0.7


def test_separation_never_pushes_into_wall_or_off_map(game):
    game.walls = [Wall(200, 0, 80, 400)]
    game.enemies = [EnemyTank(150, 51), EnemyTank(148, 50), EnemyTank(149, 60)]
    for _ in range(200):
        game.separate_enemies()
        for enemy in game.enemies:
            assert not enemy.hits_wall(game.walls)
            assert pygame.Rect(0, 0, MAP_WIDTH, MAP_HEIGHT).contains(enemy.get_rect())


@pytest.mark.parametrize("size", [ENEMY_SIZE, SNIPER_SIZE])
def test_grid_keeps_clear_of_walls_and_whole_map_stays_connected(screen, size):
    walls = main.create_walls()
    grid = NavMap(walls).grid(size)
    for x, y in map(grid.center, grid.free):
        box = pygame.Rect(x - size // 2 - 1, y - size // 2 - 1, size + 2, size + 2)
        assert box.collidelist([w.rect for w in walls]) == -1
    assert len(grid.points_within(grid.center(grid.free_list[0]), float("inf"))) == len(grid.free)


def test_path_from_against_a_wall_first_leads_away_from_it(screen):
    # Xe áp sát mép phải tường, ngay trên góc dưới: phải ra xa tường trước rồi mới vòng qua góc
    wall = Wall(1400, 1000, 300, 80)
    grid = NavMap([wall]).grid(ENEMY_SIZE)
    for y in range(1040, 1130, 5):
        path = grid.find_path((1750, y), (1500, 1300))
        assert not any(box.colliderect(wall.rect) for box in boxes_along([(1750, y)] + path, ENEMY_SIZE))
