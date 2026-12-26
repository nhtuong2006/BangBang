"""Khung nhìn ở mép bản đồ, chuột ngắm và HUD không che xe."""
import math

import pygame
import pytest

from base_tank import visible_tanks
from enemy import EnemyTank
from player_input import PlayerInput
from settings import *

HALF = PLAYER_SIZE // 2
CORNERS = [(HALF, HALF), (MAP_WIDTH - HALF, HALF), (HALF, MAP_HEIGHT - HALF), (MAP_WIDTH - HALF, MAP_HEIGHT - HALF)]


def put_player(game, corner):
    game.player.x, game.player.y = corner
    return game.player


@pytest.mark.parametrize("corner", CORNERS)
def test_player_in_a_corner_is_never_under_the_hud(game, corner):
    from hud import get_tank_area

    player = put_player(game, corner)
    area = get_tank_area(player, game.get_camera())
    assert game.screen.get_rect().contains(area)
    for name, rect, _ in game.hud.get_panels(game):
        assert not rect.colliderect(area), name


@pytest.mark.parametrize("corner", CORNERS)
def test_mouse_aims_at_the_picture_in_every_corner(game, monkeypatch, corner):
    """Đặt chuột đúng chỗ một xe địch hiện trên màn hình thì nòng phải chỉ vào xe đó."""
    player = put_player(game, corner)
    enemy = EnemyTank(corner[0] + (200 if corner[0] < 1000 else -200), corner[1] + (150 if corner[1] < 900 else -150))
    game.enemies = [enemy]
    drawn = []
    monkeypatch.setattr(enemy, "draw", lambda surface, x, y: drawn.append((enemy.x - x, enemy.y - y)))
    game.draw()
    monkeypatch.setattr(pygame.mouse, "get_pos", lambda: drawn[0])
    aim = PlayerInput().get_command(player, game.get_camera()).aim
    pivot_x, pivot_y = player.get_turret_pivot()
    assert aim == pytest.approx(math.atan2(enemy.y - pivot_y, enemy.x - pivot_x), abs=0.01)


def test_camera_still_centers_the_player_away_from_edges(game):
    put_player(game, (1200, 900))
    assert game.get_camera() == (1200 - WIDTH // 2, 900 - HEIGHT // 2)


@pytest.mark.parametrize("corner", CORNERS)
def test_no_empty_area_outside_the_map_even_when_shaking(game, monkeypatch, corner):
    put_player(game, corner)
    push = [20 if c > 500 else -20 for c in corner]
    monkeypatch.setattr(game.fx, "get_shake", lambda: push)
    empty = (255, 0, 255)
    game.screen.fill(empty)
    game.renderer.draw(game)
    for x in range(0, WIDTH, 8):
        for y in range(0, HEIGHT, 8):
            r, g, b, _ = game.screen.get_at((x, y))
            assert not (r > 150 and b > 150 and g < 60)


def test_outside_of_the_map_is_darker_than_inside(game):
    put_player(game, CORNERS[0])
    game.draw()

    def brightness(area):
        return sum(pygame.transform.average_color(game.screen, area)[:3])
    assert brightness((0, 300, 40, 300)) < brightness((130, 300, 200, 300)) * 0.7


# --- HUD mờ đi khi có xe ở dưới ---

def fade(game, name):
    for _ in range(40):
        game.draw()
    return game.hud.get_alpha(name)


def enemy_under_skills(game):
    put_player(game, (1200, 900))
    camera_x, camera_y = game.get_camera()
    enemy = EnemyTank(camera_x + WIDTH // 2, camera_y + HEIGHT - 60)
    game.enemies = [enemy]
    return enemy


def test_skill_bar_fades_only_while_a_tank_is_under_it(game):
    enemy_under_skills(game)
    assert fade(game, "skills") == HUD_FADED_ALPHA
    assert fade(game, "score") == 255
    game.enemies = []
    assert fade(game, "skills") == 255


def test_faded_bar_lets_the_tank_show_through(game):
    enemy = enemy_under_skills(game)
    spot = (WIDTH // 2 - 41 - 10, HEIGHT - 30)  # lòng một ô kỹ năng, dưới đó là xe
    fade(game, "skills")
    faded = game.screen.get_at(spot)[:3]
    game.renderer.draw(game)
    tank_only = game.screen.get_at(spot)[:3]
    game.hud.clear()
    game.enemies = []
    game.draw()
    assert enemy is not None
    solid = game.screen.get_at(spot)[:3]
    assert math.dist(faded, tank_only) < math.dist(solid, tank_only)


def test_concealed_enemy_does_not_fade_the_hud(game):
    enemy = enemy_under_skills(game)
    enemy.is_hidden, enemy.reveal_timer = True, -1
    assert visible_tanks(game.enemies) == []
    assert fade(game, "skills") == 255
