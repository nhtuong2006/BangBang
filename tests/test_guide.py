"""Màn hướng dẫn mở từ menu và lúc tạm dừng."""
import pygame
import pytest

import guide
from settings import *
from tank_cards import wrap_text
from tanks import TANK_TYPES
from test_menu import click


def key(game, code):
    game.handle_event(pygame.event.Event(pygame.KEYDOWN, key=code))


def picture(game):
    game.draw()
    return pygame.image.tobytes(game.screen, "RGB")


@pytest.mark.parametrize("state", ["START_MENU", "PAUSED"])
@pytest.mark.parametrize("leave", [pygame.K_ESCAPE, pygame.K_h, pygame.K_RETURN])
def test_opens_and_returns_to_the_same_screen(game, state, leave):
    game.game_state = state
    before = picture(game)
    for open_it in (lambda: key(game, pygame.K_h), lambda: click(game, "Hướng dẫn")):
        open_it()
        assert picture(game) != before
        key(game, leave)
        assert not game.menu.overlay and game.game_state == state and picture(game) == before


@pytest.mark.parametrize("state", ["TANK_SELECT", "PLAYING", "COUNTDOWN", "GAME_OVER"])
def test_h_does_nothing_elsewhere(game, state):
    game.game_state = state
    key(game, pygame.K_h)
    assert not game.menu.overlay


def test_two_pages(game):
    game.game_state = "PAUSED"
    key(game, pygame.K_h)
    first = picture(game)
    key(game, pygame.K_RIGHT)
    second = picture(game)
    click(game, "Điều khiển")
    assert picture(game) == first != second
    click(game, "Đã hiểu")
    assert not game.menu.overlay


def test_shows_the_right_tank(game):
    """Ở menu là tank đang chọn, lúc tạm dừng là chiếc đang lái."""
    game.tank = "scout"
    game.start()
    game.tank = "heavy"
    game.game_state = "PAUSED"
    key(game, pygame.K_h)
    assert game.menu.overlay.kind.id == "scout"
    key(game, pygame.K_ESCAPE)
    game.game_state = "START_MENU"
    key(game, pygame.K_h)
    assert game.menu.overlay.kind.id == "heavy"


@pytest.mark.parametrize("tank", TANK_TYPES)
def test_skill_texts_fit_in_two_lines(screen, tank):
    for skill in TANK_TYPES[tank].skills:
        assert len(wrap_text(skill.text, 14, guide.RIGHT.width - 100)) <= 2
    guide.build_control_page(TANK_TYPES[tank])


def test_enemy_texts_stay_inside_their_cards(screen):
    assert {entry[0].KIND for entry in guide.ENEMIES} == {"tank", "sniper", "kamikaze", "boss"}
    for *_, habit, answer in guide.ENEMIES:
        lines = len(wrap_text(habit, 15, 278)) + len(wrap_text(answer, 15, 278))
        assert 62 + 20 * lines + 33 <= 254 - 8


def test_reading_does_not_change_the_match(game):
    game.game_state = "PAUSED"
    before = game.rng.getstate(), game.player.hp, len(game.enemies)
    key(game, pygame.K_h)
    game.update(None, 1000)
    picture(game)
    assert (game.rng.getstate(), game.player.hp, len(game.enemies)) == before
    game.handle_event(pygame.event.Event(pygame.QUIT))
    assert not game.running
