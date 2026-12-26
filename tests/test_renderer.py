import random

import pygame
import pytest

from bush import Bush
from command import Command
from conftest import Keys
from enemy import EnemyTank, KamikazeEnemy, SniperEnemy
from settings import *
from tank import Tank
from wall import Wall


def frame(game, draws=40):
    """Vẽ đủ nhiều lần để độ mờ của bụi cỏ ổn định rồi lấy ảnh màn hình."""
    for _ in range(draws):
        game.draw()
    return pygame.image.tobytes(game.screen, "RGB")


@pytest.fixture
def meadow(game):
    game.bushes = [Bush(1100, 900, 256, 256)]
    game.player.x, game.player.y = 900, 1000
    return game


def hide(enemy):
    enemy.is_hidden = True
    enemy.reveal_timer = -1
    return enemy


@pytest.mark.parametrize("enemy_type", [EnemyTank, SniperEnemy, KamikazeEnemy])
@pytest.mark.parametrize("player_in_bush", [False, True])
def test_concealed_enemy_leaves_no_trace_on_screen(meadow, enemy_type, player_in_bush):
    if player_in_bush:
        meadow.player.x, meadow.player.y = 1215, 1010
    empty = frame(meadow)
    enemy = hide(enemy_type(1228, 1028))
    enemy.hp = enemy.max_hp / 2
    meadow.enemies = [enemy]
    assert frame(meadow) == empty


def test_concealed_enemy_leaves_no_tracks(meadow):
    enemy = hide(EnemyTank(1200, 1028))
    for _ in range(60):
        enemy.move(Command(1, 0), [], meadow.tracks)
    assert meadow.tracks == []


def test_bush_fades_only_for_visible_tanks(meadow):
    bush = meadow.bushes[0]
    enemy = hide(EnemyTank(1228, 1028))
    meadow.enemies = [enemy]
    frame(meadow)
    assert bush.alpha == 255
    enemy.reveal_timer = float("inf")  # vừa bắn nên bị lộ
    frame(meadow)
    assert bush.alpha == BUSH_FADED_ALPHA
    meadow.enemies = []
    frame(meadow)
    assert bush.alpha == 255
    meadow.player.x, meadow.player.y = 1228, 1028
    frame(meadow)
    assert bush.alpha == BUSH_FADED_ALPHA


def test_bush_covers_tank(meadow):
    meadow.player.x, meadow.player.y = 1228, 1028
    camera_x, camera_y = meadow.get_camera()
    bush = meadow.bushes[0]
    frame(meadow)
    covered = meadow.screen.get_at((int(1228 - camera_x), int(1000 - camera_y)))
    meadow.bushes = []
    frame(meadow)
    assert meadow.screen.get_at((int(1228 - camera_x), int(1000 - camera_y))) != covered


def test_wall_and_tank_cast_shadow_down_right(meadow):
    meadow.bushes = []
    meadow.player.x, meadow.player.y = 1000, 1000
    meadow.walls = [Wall(700, 900, 80, 80)]
    camera_x, camera_y = map(int, meadow.get_camera())

    def brightness(x, y):
        return sum(meadow.screen.get_at((x - camera_x, y - camera_y))[:3])

    frame(meadow)
    lit = [brightness(698, y) for y in range(910, 970, 5)]
    shaded = [brightness(783, y) for y in range(915, 975, 5)]
    assert sum(shaded) < sum(lit) * 0.85


def test_drawing_does_not_touch_game_randomness(meadow):
    meadow.enemies = [EnemyTank(1100, 800)]
    before = meadow.rng.getstate(), random.getstate()
    frame(meadow, 5)
    assert (meadow.rng.getstate(), random.getstate()) == before


def test_ground_is_the_same_every_time(screen):
    import assets
    from renderer import build_ground

    first = pygame.image.tobytes(build_ground(), "RGB")
    assert pygame.image.tobytes(build_ground(), "RGB") == first


def test_corners_are_darker_than_center(screen):
    from renderer import build_vignette

    vignette = build_vignette()
    assert vignette.get_at((WIDTH // 2, HEIGHT // 2))[3] == 0
    assert vignette.get_at((2, 2))[3] > 50
