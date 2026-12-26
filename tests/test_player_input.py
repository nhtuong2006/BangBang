import math

import pygame

from command import DASH, HOMING, SHIELD, SPREAD
from conftest import Keys
from player_input import PlayerInput
from tank import Tank


def test_held_keys_become_direction_and_skills():
    command = Keys(pygame.K_LEFT, pygame.K_s, pygame.K_SPACE, pygame.K_e, firing=True)
    assert (command.move_x, command.move_y) == (-1, 1)
    assert command.skills == {DASH, SHIELD}
    assert command.fire


def test_quick_presses_count_exactly_once(screen):
    source, player = PlayerInput(), Tank(1000, 1000)
    source.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1))
    source.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=3))
    source.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_q))
    first = source.get_command(player, (0, 0))
    assert first.fire and first.skills == {HOMING, SPREAD}
    second = source.get_command(player, (0, 0))
    assert not second.fire and not second.skills


def test_aim_accounts_for_camera(screen, monkeypatch):
    monkeypatch.setattr(pygame.mouse, "get_pos", lambda: (100, 300))
    command = PlayerInput().get_command(Tank(1000, 1000), (900, 800))
    assert command.aim == math.pi / 2


def test_command_skills_reach_the_tank(game):
    source = PlayerInput()
    source.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_q))
    source.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=3))
    game.update(source.get_command(game.player, game.get_camera()), 16)
    assert len(game.player_bullets) == 4
