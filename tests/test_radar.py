"""Bản đồ nhỏ và mũi tên chỉ địch ngoài màn hình."""
import math

import pygame
import pytest

from bush import Bush
from enemy import EnemyTank, KamikazeEnemy, SniperEnemy
from hud import MINIMAP_RECT, get_arrows, to_minimap
from item import Item
from settings import *
from wall import Wall


@pytest.fixture
def field(game):
    game.player.x, game.player.y = 1200, 900
    return game


def hud_picture(game):
    """Chỉ vẽ HUD lên nền trơn, để mọi khác biệt đều do HUD."""
    game.screen.fill((60, 90, 40))
    game.hud.draw(game.screen, game)
    return pygame.image.tobytes(game.screen, "RGB")


def hide(enemy):
    enemy.is_hidden, enemy.reveal_timer = True, -1
    return enemy


@pytest.mark.parametrize("enemy_type", [EnemyTank, SniperEnemy, KamikazeEnemy])
@pytest.mark.parametrize("position", [(300, 300), (1300, 1000), (1200, 1260), (2300, 1700)])
def test_concealed_enemy_never_shows_on_the_hud(field, enemy_type, position):
    empty = hud_picture(field)
    field.enemies = [hide(enemy_type(*position))]
    assert hud_picture(field) == empty
    field.enemies[0].reveal_timer = float("inf")  # vừa bắn nên bị lộ
    assert hud_picture(field) != empty


def test_concealed_enemy_does_not_take_an_arrow_from_others(field):
    field.enemies = [hide(EnemyTank(1200, 1500))] + [EnemyTank(x, 100) for x in (900, 1200, 1500)]
    assert len(get_arrows(field, field.get_camera(), [])) == 3
    assert all(math.sin(angle) < 0 for _, angle in get_arrows(field, field.get_camera(), []))


def test_minimap_shows_enemy_at_the_right_place(field):
    field.enemies = [EnemyTank(600, 450)]
    hud_picture(field)
    x, y = to_minimap(600, 450, MINIMAP_RECT)
    assert (x, y) == (MINIMAP_RECT.x + 42, MINIMAP_RECT.y + 32)
    r, g, b, _ = field.screen.get_at((x, y))
    assert r > 180 and r > g + 80


def test_minimap_shows_walls_bushes_and_items(field):
    pictures = [hud_picture(field)]
    field.walls = [Wall(300, 300, 400, 80)]
    pictures.append(hud_picture(field))
    field.bushes = [Bush(1700, 300, 256, 256)]
    pictures.append(hud_picture(field))
    field.items = [Item(1900, 1500, "HP")]
    pictures.append(hud_picture(field))
    assert len(set(pictures)) == 4


def test_minimap_stays_inside_its_frame_at_map_corners(field):
    for corner in [(40, 40), (MAP_WIDTH - 40, MAP_HEIGHT - 40)]:
        field.player.x, field.player.y = corner
        field.player.hp = 0  # ẩn các khung khác của người chơi
        hud_picture(field)
        frame = MINIMAP_RECT.inflate(4, 4)
        for x in range(frame.left, frame.right):
            assert field.screen.get_at((x, frame.top - 1))[:3] == (60, 90, 40)
        field.player.hp = 100


# --- Mũi tên ---

@pytest.mark.parametrize("position, expected", [((2200, 900), 0), ((1200, 1700), 90), ((200, 900), 180), ((1200, 100), -90)])
def test_arrow_points_at_enemy(field, position, expected):
    field.enemies = [EnemyTank(*position)]
    (spot, angle), = get_arrows(field, field.get_camera(), [])
    assert math.degrees(angle) == pytest.approx(expected, abs=1) or expected == 180 and abs(math.degrees(angle)) > 179
    assert field.screen.get_rect().collidepoint(spot)


def test_only_three_nearest_off_screen_enemies(field):
    near = [EnemyTank(1200, 1500), EnemyTank(1950, 900), EnemyTank(400, 900)]
    field.enemies = [EnemyTank(100, 100), EnemyTank(1300, 900)] + near  # một xe ở xa, một xe trên màn hình
    assert len(get_arrows(field, field.get_camera(), [])) == 3
    field.enemies = near
    three = get_arrows(field, field.get_camera(), [])
    field.enemies = [EnemyTank(100, 100), EnemyTank(1300, 900)] + near
    assert get_arrows(field, field.get_camera(), []) == three


def test_arrows_avoid_hud_panels(field):
    panels = [rect for _, rect, _ in field.hud.get_panels(field)]
    for player in [(1200, 900), (40, 40), (MAP_WIDTH - 40, MAP_HEIGHT - 40)]:
        field.player.x, field.player.y = player
        for x in range(50, MAP_WIDTH, 170):
            for y in range(50, MAP_HEIGHT, 170):
                field.enemies = [EnemyTank(x, y)]
                for spot, _ in get_arrows(field, field.get_camera(), panels):
                    area = pygame.Rect(0, 0, 26, 26)
                    area.center = spot
                    assert area.collidelist(panels) == -1
                    assert field.screen.get_rect().contains(area)
