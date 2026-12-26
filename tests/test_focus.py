"""Tự tạm dừng khi cửa sổ mất focus, và phím đang giữ lúc đó không bị kẹt."""
import pygame
import pytest

from game_loop import handle_events
from player_input import PlayerInput
from settings import *

LOST, MINIMIZED = pygame.event.Event(pygame.WINDOWFOCUSLOST), pygame.event.Event(pygame.WINDOWMINIMIZED)


@pytest.fixture
def hands(monkeypatch):
    """Phím và nút chuột đang giữ theo như pygame báo, đổi được giữa chừng."""
    state = type("Hands", (), {"keys": set(), "buttons": (False, False, False), "focused": False})()
    monkeypatch.setattr(pygame.key, "get_pressed", lambda: type("K", (), {"__getitem__": lambda self, key: key in state.keys})())
    monkeypatch.setattr(pygame.mouse, "get_pressed", lambda: state.buttons)
    monkeypatch.setattr(pygame.key, "get_focused", lambda: state.focused)
    return state


@pytest.mark.parametrize("event", [LOST, MINIMIZED])
def test_pauses_while_playing(game, hands, event):
    game.handle_event(event)
    assert game.game_state == "PAUSED"


@pytest.mark.parametrize("state", ["START_MENU", "TANK_SELECT", "PAUSED", "GAME_OVER", "VICTORY"])
def test_other_screens_are_left_alone(game, hands, state):
    game.game_state = state
    game.handle_event(LOST), game.handle_event(MINIMIZED)
    assert game.game_state == state


def test_fullscreen_switch_is_not_a_lost_focus(game, hands):
    hands.focused = True # F11: báo mất rồi có lại ngay
    game.handle_event(LOST)
    assert game.game_state == "PLAYING"


def test_held_keys_do_not_stick(game, hands):
    source = PlayerInput()
    hands.keys, hands.buttons = {pygame.K_d, pygame.K_SPACE}, (True, False, True)
    before = source.get_command(game.player, (0, 0))
    assert before.move_x == 1 and before.fire and before.skills
    handle_events(game, source, [pygame.event.Event(pygame.KEYDOWN, key=pygame.K_q), LOST])
    game.game_state = "PLAYING"
    after = source.get_command(game.player, (0, 0)) # Vẫn báo đang giữ dù thật ra đã nhả ở cửa sổ khác
    assert (after.move_x, after.fire, after.skills, after.held) == (0, False, frozenset(), frozenset())

    # Bấm lại, hoặc nhả ra rồi giữ, thì tính như thường
    handle_events(game, source, [pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=(0, 0))])
    source.get_command(game.player, (0, 0))
    hands.keys = set()
    source.get_command(game.player, (0, 0))
    hands.keys = {pygame.K_d}
    again = source.get_command(game.player, (0, 0))
    assert again.move_x == 1 and again.fire


def test_presses_waiting_when_the_match_pauses_are_forgotten(game, hands):
    source = PlayerInput()
    handle_events(game, source, [pygame.event.Event(pygame.KEYDOWN, key=pygame.K_q), pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE)])
    assert game.game_state == "PAUSED"
    assert not source.get_command(game.player, (0, 0)).skills
