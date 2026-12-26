"""Kiểm tra dữ liệu của MỌI map trong maps.py. Thêm map mới thì các test này tự chạy cho map đó."""
import math
import random

import pygame
import pytest

from ai import BotBrain, World, aim_at, is_in_view, is_shot_clear
from bush import create_bushes
from enemy import BossEnemy
from main import ENEMY_KINDS, Game
from maps import DEFAULT_MAP, MAPS, GameMap
from pathfinding import NavMap
from renderer import BORDERS
from settings import *
from wall import create_walls

SIZES = sorted({PLAYER_SIZE} | {enemy_class.SIZE for enemy_class in ENEMY_KINDS.values()})
AREA = pygame.Rect(0, 0, MAP_WIDTH, MAP_HEIGHT)


@pytest.fixture(params=list(MAPS))
def world(request, screen):
    """Ván đang chơi trên từng map."""
    game = Game(screen, random.Random(3))
    game.load_map(request.param)
    game.reset()
    game.game_state = "PLAYING"
    return game


def test_boss_is_one_of_the_sizes():
    assert SIZES[-1] == BOSS_SIZE == 160


@pytest.mark.parametrize("size", SIZES)
def test_free_cells_form_one_region(world, size):
    grid = world.nav.grid(size)
    assert len(grid.points_within(grid.center(grid.free_list[0]), math.inf)) == len(grid.free) > 500


def test_walls_and_bushes_are_inside_the_map(world):
    assert all(AREA.contains(wall.rect) for wall in world.walls)
    assert all(AREA.contains(bush.leaf_rect) for bush in world.bushes)


def test_player_starts_in_the_open(world):
    x, y = world.map.start
    assert (world.player.x, world.player.y) == (x, y)
    assert world.nav.grid(BOSS_SIZE).is_free(x, y) # Rộng hơn hẳn thân xe, bước đầu tiên không vướng gì


def test_bushes_do_not_touch_walls(world):
    for bush in world.bushes:
        assert bush.leaf_rect.collidelist([wall.rect for wall in world.walls]) == -1, tuple(bush.rect)


def test_every_bush_can_hide_a_player(world):
    grid = world.nav.grid(PLAYER_SIZE)
    for bush in world.bushes:
        assert grid.is_free(*bush.rect.center), tuple(bush.rect)


@pytest.mark.parametrize("size", SIZES)
def test_room_to_spawn_far_from_the_player(world, size):
    """Người chơi đứng ở đâu thì cũng còn nhiều chỗ cho địch ra ở xa."""
    cells = list(map(world.nav.grid(size).center, world.nav.grid(size).free_list))
    for place in map(world.nav.grid(PLAYER_SIZE).center, world.nav.grid(PLAYER_SIZE).free_list[::7]):
        assert sum(math.dist(cell, place) >= MIN_SPAWN_DISTANCE for cell in cells) > 100


def test_boss_can_shoot_every_place_the_player_can_stand(world):
    boss = BossEnemy(0, 0)
    brain, player, grid = BotBrain(boss, random.Random(1), DIFFICULTIES["Vừa"]), world.player, world.nav.grid(PLAYER_SIZE)
    for player.x, player.y in map(grid.center, grid.free_list):
        view = World(player, world.walls, world.nav, 0, pygame.Rect(*world.get_camera(), WIDTH, HEIGHT))
        spot = brain.find_firing_spot(view)
        assert spot is not None, (player.x, player.y)
        boss.x, boss.y = spot
        assert is_in_view(boss, view.view) and is_shot_clear(boss, player, aim_at(boss, player)[0], world.walls)


def test_looks_are_known(world):
    assert world.map.border in BORDERS and world.map.name
    world.draw()


def test_loading_a_map_replaces_everything(world):
    assert [tuple(wall.rect) for wall in world.walls] == [tuple(rect) for rect in world.map.walls]
    assert world.nav.walls is world.walls
    assert [tuple(bush.rect) for bush in world.bushes] == [tuple(rect) for rect in world.map.bushes]


def test_a_new_map_needs_only_one_entry(screen, monkeypatch):
    monkeypatch.setitem(MAPS, "plain", GameMap(id="plain", name="Map Thử", start=(600, 600), walls=((1200, 800, 80, 240),), bushes=((300, 300, 256, 256),)))
    game = Game(screen, random.Random(3))
    game.load_map("plain")
    game.start()
    game.draw()
    assert (game.player.x, game.player.y) == (600, 600) and len(game.walls) == len(game.bushes) == 1


def test_meadow_is_unchanged(screen):
    """Đồng Cỏ là map gốc: đổi dù chỉ một bức tường thì kỷ lục cũ không còn so sánh được."""
    meadow = MAPS[DEFAULT_MAP]
    assert (meadow.id, meadow.name, meadow.start) == ("meadow", "Đồng Cỏ", (1000, 1000))
    assert len(create_walls()) == 18 and len(create_bushes()) == 5
    assert sum(x * 3 + y * 5 + w * 7 + h * 11 for x, y, w, h in meadow.walls + meadow.bushes) == 246104 # Tính từ bản 1.1
