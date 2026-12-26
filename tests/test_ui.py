import pygame
import pytest

import hud
from command import Command
from conftest import Keys
from enemy import EnemyTank
from settings import *
from tank import Tank


def bar_color(tank, across):
    """Màu của thanh máu tại vị trí across (0 = mép trái, 1 = mép phải)."""
    surface = pygame.Surface((300, 300))
    surface.fill((90, 90, 90))
    tank.x, tank.y = 150, 150
    tank.draw_bars(surface, 0, 0)
    width = round(tank.size * BAR_WIDTH_RATIO)
    y = round(150 - tank.size // 2 - HP_BAR_OFFSET + BAR_HEIGHT / 2)
    return surface.get_at((round(150 - width / 2 + width * across), y))[:3]


def test_player_bar_is_green_and_enemy_bar_is_red(screen):
    r, g, b = bar_color(Tank(0, 0), 0.5)
    assert g > r + 60 and g > b + 60
    r, g, b = bar_color(EnemyTank(0, 0), 0.5)
    assert r > g + 60 and r > b + 60


@pytest.mark.parametrize("tank_type", [Tank, EnemyTank])
def test_bar_empties_from_the_right(screen, tank_type):
    tank = tank_type(0, 0)
    tank.hp = tank.max_hp * 0.4
    assert max(bar_color(tank, 0.2)) > 120
    assert max(bar_color(tank, 0.7)) < 70


# --- Báo thiếu năng lượng ---

SKILL_NAMES = ["dash", "shield", "spread", "homing"]


@pytest.mark.parametrize("name", SKILL_NAMES)
def test_using_a_skill_without_energy_gives_a_warning(game, name):
    game.player.mp = 5
    game.update(Command(skills=frozenset({name})), 16)
    assert game.hud.get_warning() == name


@pytest.mark.parametrize("name", SKILL_NAMES)
def test_no_warning_when_skill_works_or_is_cooling_down(game, name):
    command = Command(skills=frozenset({name}))
    game.update(command, 16)
    assert game.hud.get_warning() is None
    game.player.mp = 0
    game.update(command, 16)  # đang hồi chiêu, ô kỹ năng đã hiện số giây
    assert game.hud.get_warning() is None


def test_warning_goes_away(game):
    game.player.mp = 0
    game.update(Command(skills=frozenset({"dash"})), 16)
    game.update(Keys(), ENERGY_WARNING_TIME + 50)
    assert game.hud.get_warning() is None


def test_new_match_has_no_old_warning(game):
    game.player.mp = 0
    game.update(Command(skills=frozenset({"dash"})), 16)
    game.reset()
    assert game.hud.get_warning() is None


def slots_image(game):
    area = pygame.Rect(0, HEIGHT - 110, WIDTH, 110)
    game.draw()
    return pygame.image.tobytes(game.screen.subsurface(area), "RGB")


def test_slot_looks_different_when_energy_is_missing(game):
    full = slots_image(game)
    game.player.mp = 0
    assert slots_image(game) != full


def test_interface_is_built_once(game, monkeypatch):
    game.draw()
    monkeypatch.setattr(pygame.transform, "smoothscale", None)  # dựng lại sẽ lỗi
    monkeypatch.setattr(pygame.font, "SysFont", None)
    game.draw()


def test_slot_texts_fit(screen):
    for skill in hud.SKILLS:
        for text in (skill.key, skill.label):
            assert hud.get_text(text, hud.SLOT_TEXT_SIZE, WHITE).get_width() <= hud.SLOT_SIZE - 8
