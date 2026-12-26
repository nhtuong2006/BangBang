import random

import pygame
import pytest

from conftest import Keys, finish_countdown
from player_input import PlayerInput
from settings import *


def mouse(kind, position, button=1):
    return pygame.event.Event(kind, button=button, pos=position)


def press(game, position, button=1):
    game.handle_event(mouse(pygame.MOUSEBUTTONDOWN, position, button))


def release(game, position, button=1):
    game.handle_event(mouse(pygame.MOUSEBUTTONUP, position, button))


def find(game, label):
    return next(b for b in game.menu.get_buttons() if b.label == label).rect.center


def click(game, label, button=1):
    position = find(game, label)
    press(game, position, button)
    release(game, position, button)


def finish(game, state="GAME_OVER"):
    game.game_state = state
    game.update(Keys(), END_SCREEN_DELAY)


# --- Bấm chuột ---

def test_start_button_begins_a_new_match(game):
    game.game_state = "START_MENU"
    game.score = 90
    click(game, "Bắt đầu")
    assert game.game_state == "TANK_SELECT"
    click(game, "Vào trận")
    assert game.game_state == "PLAYING" and game.score == 0


@pytest.mark.parametrize("name", list(DIFFICULTIES))
def test_difficulty_buttons(game, name):
    game.game_state = "START_MENU"
    click(game, name)
    assert game.difficulty == name and game.game_state == "START_MENU"


def test_quit_button(game):
    game.game_state = "START_MENU"
    click(game, "Thoát")
    assert game.running
    click(game, "Có")
    assert not game.running


def test_pause_buttons(game):
    game.game_state = "PAUSED"
    game.score = 30
    click(game, "Tiếp tục")
    finish_countdown(game)
    assert game.score == 30
    game.game_state = "PAUSED"
    click(game, "Về menu")
    click(game, "Có")
    assert game.game_state == "START_MENU"


@pytest.mark.parametrize("state", ["GAME_OVER", "VICTORY"])
def test_end_buttons(game, state):
    game.score = 30
    finish(game, state)
    click(game, "Chơi lại")
    assert game.game_state == "PLAYING" and game.score == 0
    finish(game, state)
    click(game, "Về menu")
    assert game.game_state == "START_MENU"


def test_keys_shown_on_buttons_do_the_same_thing(game):
    """Phím cũ và nút phải luôn đi cùng nhau."""
    for state, key, expected in [("START_MENU", pygame.K_RETURN, "TANK_SELECT"), ("TANK_SELECT", pygame.K_RETURN, "PLAYING"),
                                 ("TANK_SELECT", pygame.K_ESCAPE, "START_MENU"), ("PAUSED", pygame.K_ESCAPE, "COUNTDOWN"),
                                 ("PAUSED", pygame.K_c, "COUNTDOWN"), ("PAUSED", pygame.K_q, "START_MENU"),
                                 ("GAME_OVER", pygame.K_r, "PLAYING"), ("VICTORY", pygame.K_q, "START_MENU")]:
        game.game_state = state
        game.handle_event(pygame.event.Event(pygame.KEYDOWN, key=key))
        if game.menu.overlay: # Bỏ ván đang chơi thì bị hỏi lại
            click(game, "Có")
        assert game.game_state == expected


# --- Tránh bấm nhầm ---

def test_only_left_button_on_a_button_counts(game):
    game.game_state = "PAUSED"
    click(game, "Tiếp tục", button=3)
    press(game, (5, 5))
    release(game, (5, 5))
    assert game.game_state == "PAUSED"


def test_dragging_off_or_onto_a_button_does_nothing(game):
    game.game_state = "PAUSED"
    target = find(game, "Tiếp tục")
    press(game, target)
    release(game, (5, 5))
    press(game, (5, 5))
    release(game, target)
    assert game.game_state == "PAUSED"


def test_press_does_not_carry_over_to_another_screen(game):
    game.game_state = "PAUSED"
    target = find(game, "Về menu")
    press(game, target)
    game.game_state = "GAME_OVER"
    release(game, target)
    assert game.game_state == "GAME_OVER"


def test_clicking_resume_does_not_fire(game):
    """Đi đúng thứ tự của vòng lặp chính: Game nhận sự kiện trước, rồi tới PlayerInput nếu đang chơi."""
    game.game_state = "PAUSED"
    source = PlayerInput()
    target = find(game, "Tiếp tục")
    for kind in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP):
        event = mouse(kind, target)
        game.handle_event(event)
        if game.game_state == "PLAYING":
            source.handle_event(event)
        game.update(source.get_command(game.player, game.get_camera()), 16)
    game.update(source.get_command(game.player, game.get_camera()), RESUME_COUNTDOWN)
    game.update(source.get_command(game.player, game.get_camera()), 16)
    assert game.game_state == "PLAYING" and game.player_bullets == []


def test_end_buttons_wait_so_frantic_shooting_does_not_restart(game):
    finish(game)
    target = find(game, "Chơi lại")
    game.start()
    game.game_state = "GAME_OVER"
    game.update(Keys(), 16)
    press(game, target)
    release(game, target)
    assert game.game_state == "GAME_OVER"


def test_end_panel_waits_for_the_explosion(game):
    game.game_state = "GAME_OVER"
    game.draw()
    early = pygame.image.tobytes(game.screen, "RGB")
    game.renderer.draw(game)
    assert pygame.image.tobytes(game.screen, "RGB") == early  # chưa có gì đè lên trận đấu
    game.end_time = END_SCREEN_DELAY
    game.draw()
    assert pygame.image.tobytes(game.screen, "RGB") != early


# --- Hình ảnh ---

@pytest.mark.parametrize("state", ["START_MENU", "TANK_SELECT", "PAUSED", "GAME_OVER", "VICTORY"])
def test_buttons_fit_and_do_not_overlap(game, state):
    finish(game, state)
    rects = [b.rect for b in game.menu.get_buttons()]
    assert rects
    for i, rect in enumerate(rects):
        assert game.screen.get_rect().contains(rect)
        assert rect.collidelist(rects[i + 1:]) == -1


@pytest.mark.parametrize("state", ["START_MENU", "TANK_SELECT", "PAUSED", "GAME_OVER", "VICTORY"])
def test_screens_are_built_once(game, monkeypatch, state):
    finish(game, state)
    game.draw()
    monkeypatch.setattr(pygame.transform, "smoothscale", None)
    monkeypatch.setattr(pygame.font, "SysFont", None)
    game.draw()


def test_menu_background_does_not_touch_the_match(game):
    game.game_state = "START_MENU"
    before = game.rng.getstate(), random.getstate(), game.player, list(game.enemies)
    game.draw()
    assert (game.rng.getstate(), random.getstate(), game.player, list(game.enemies)) == before


def test_hovered_button_lights_up(game, monkeypatch):
    game.game_state = "PAUSED"
    rect = next(b for b in game.menu.get_buttons() if b.label == "Tiếp tục").rect
    spot = (rect.x + 14, rect.centery)
    monkeypatch.setattr(pygame.mouse, "get_pos", lambda: (0, 0))
    game.draw()
    normal = sum(game.screen.get_at(spot)[:3])
    monkeypatch.setattr(pygame.mouse, "get_pos", lambda: rect.center)
    game.draw()
    assert sum(game.screen.get_at(spot)[:3]) > normal + 30
