"""Bảng hỏi lại trước khi bỏ ván hoặc thoát game."""
import pygame
import pytest

from settings import *
from test_menu import click, find, mouse, press, release

ASKING = [("PAUSED", pygame.K_q), ("START_MENU", pygame.K_ESCAPE), ("START_MENU", pygame.K_q)]


def key(game, code):
    game.handle_event(pygame.event.Event(pygame.KEYDOWN, key=code))


def ask(game, state, code):
    game.game_state = state
    game.score = 70
    key(game, code)
    assert game.menu.overlay and game.running and game.game_state == state


def test_restart_from_pause(game):
    game.tank = "scout"
    game.start()
    old = game.player
    ask(game, "PAUSED", pygame.K_r)
    key(game, pygame.K_RETURN)
    assert game.player is old and game.game_state == "PAUSED"
    click(game, "Chơi lại")
    game.waves.number = 3
    click(game, "Có")
    assert game.game_state == "PLAYING" and game.player is not old and game.score == 0
    assert game.player.kind.id == "scout" and game.waves.number == 1
    # Ván bỏ dở vẫn tính kỷ lục, và ván mới chưa bị coi là đã ghi
    assert game.storage.records[DEFAULT_DIFFICULTY] == {"score": 70, "wave": 3}
    assert not game.is_recorded and not game.is_new_record


def happened(game, state):
    return game.game_state == "START_MENU" if state == "PAUSED" else not game.running


@pytest.mark.parametrize("state, code", ASKING)
@pytest.mark.parametrize("answer", [[pygame.K_ESCAPE], [pygame.K_RETURN], [pygame.K_LEFT, pygame.K_RIGHT, pygame.K_RETURN]])
def test_no_is_the_default(game, state, code, answer):
    ask(game, state, code)
    for one in answer:
        key(game, one)
    assert not game.menu.overlay and game.running and game.game_state == state
    assert game.storage.records[DEFAULT_DIFFICULTY]["score"] == 0


@pytest.mark.parametrize("state, code", ASKING)
@pytest.mark.parametrize("enter", [pygame.K_RETURN, pygame.K_KP_ENTER])
def test_yes_by_keyboard(game, state, code, enter):
    ask(game, state, code)
    key(game, pygame.K_LEFT)
    key(game, enter)
    assert happened(game, state) and not game.menu.overlay
    assert game.storage.records[DEFAULT_DIFFICULTY]["score"] == (70 if state == "PAUSED" else 0)


@pytest.mark.parametrize("state, label", [("PAUSED", "Về menu"), ("START_MENU", "Thoát")])
def test_by_mouse(game, state, label):
    game.game_state = state
    click(game, label)
    click(game, "Không")
    assert not game.menu.overlay and game.running and game.game_state == state
    click(game, label)
    click(game, "Có")
    assert happened(game, state)


def test_pointing_at_a_button_selects_it(game):
    ask(game, "PAUSED", pygame.K_q)
    game.handle_event(mouse(pygame.MOUSEMOTION, find(game, "Có")))
    key(game, pygame.K_RETURN)
    assert game.game_state == "START_MENU"


def test_the_screen_below_does_not_react(game):
    game.game_state = "PAUSED"
    spot = find(game, "Tiếp tục")
    track = game.menu.get_sliders()[0].track
    volume = game.storage.music_volume
    key(game, pygame.K_q)
    for place in (spot, track.midleft):
        press(game, place), release(game, place)
    key(game, pygame.K_c)
    assert game.game_state == "PAUSED" and game.menu.overlay and game.storage.music_volume == volume


def test_window_button_quits_at_once_and_records(game):
    ask(game, "PAUSED", pygame.K_q)
    game.handle_event(pygame.event.Event(pygame.QUIT))
    assert not game.running and game.storage.records[DEFAULT_DIFFICULTY]["score"] == 70


@pytest.mark.parametrize("state", ["GAME_OVER", "VICTORY"])
def test_finished_match_does_not_ask(game, state):
    game.game_state, game.end_time = state, END_SCREEN_DELAY
    key(game, pygame.K_q)
    assert game.game_state == "START_MENU" and not game.menu.overlay


def test_mute_still_works_and_it_is_drawn(game):
    game.game_state = "PAUSED"
    game.draw()
    plain = pygame.image.tobytes(game.screen, "RGB")
    key(game, pygame.K_q)
    game.draw()
    assert pygame.image.tobytes(game.screen, "RGB") != plain
    key(game, pygame.K_m)
    assert game.storage.muted and game.menu.overlay
