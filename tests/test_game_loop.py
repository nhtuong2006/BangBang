"""Tốc độ game không phụ thuộc FPS của máy."""
import random

import pygame
import pytest

from game_loop import FixedStep, run_steps
from main import Game
from player_input import PlayerInput
from settings import *
from tanks import TANK_TYPES


@pytest.fixture
def hold(monkeypatch):
    """hold(K_d) giữ phím này, và giữ chuột trái."""
    def start(*keys, buttons=(True, False, False)):
        monkeypatch.setattr(pygame.key, "get_pressed", lambda: type("K", (), {"__getitem__": lambda self, key: key in keys})())
        monkeypatch.setattr(pygame.mouse, "get_pressed", lambda: buttons)
    return start


def new_game(screen, tank=DEFAULT_TANK):
    game = Game(screen, random.Random(1))
    game.tank, game.walls, game.bushes = tank, [], []
    game.start()
    game.next_spawn_time = float("inf")
    return game


def play_one_second(screen, tank, frames):
    """frames: thời gian (ms) của từng khung hình. Trả về (quãng đường, số đạn, năng lượng, đồng hồ)."""
    game, source, stepper, fired = new_game(screen, tank), PlayerInput(), FixedStep(), []
    game.player.mp = 0
    game.audio.player_shot = lambda bullets, sound: fired.extend(bullets)
    x = game.player.x
    for elapsed in frames:
        run_steps(game, source, stepper, elapsed)
    from game_clock import game_clock
    return game.player.x - x, len(fired), game.player.mp, game_clock.get_ticks()


def uneven(fps):
    rng = random.Random(fps)
    frames = [rng.uniform(0.6, 1.4) for _ in range(fps)]
    return [frame * 1000 / sum(frames) for frame in frames]


@pytest.mark.parametrize("tank", TANK_TYPES)
def test_same_distance_and_shots_at_any_fps(screen, hold, tank):
    hold(pygame.K_d)
    expected = play_one_second(screen, tank, [STEP] * 60)
    assert expected[0] == pytest.approx(60 * TANK_TYPES[tank].speed) and expected[1] >= 2
    for frames in ([1000 / 30] * 30, [1000 / 144] * 144, uneven(30), uneven(60), uneven(144)):
        assert play_one_second(screen, tank, frames) == pytest.approx(expected, rel=0.03)


def test_long_run_does_not_drift():
    stepper = FixedStep()
    assert sum(stepper.advance(1000 / 144) for _ in range(144 * 60)) == pytest.approx(3600, abs=1)


def test_very_slow_machine_slows_down_instead_of_freezing():
    stepper = FixedStep()
    assert stepper.advance(5000) == MAX_CATCH_UP_STEPS
    assert stepper.advance(0) == 0      # Phần dư bị bỏ, không dồn sang khung sau
    assert stepper.advance(STEP) == 1


def test_waits_until_the_next_step():
    stepper = FixedStep()
    stepper.advance(STEP + 4)
    assert stepper.get_wait(2) == 11    # 16,7 - 4 - 2
    assert stepper.get_wait(50) == 0


def press_everything(source):
    source.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1))
    source.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=3))
    source.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_q))


def test_quick_presses_count_only_in_the_first_step(screen, monkeypatch):
    game, source, commands = new_game(screen), PlayerInput(), []
    monkeypatch.setattr(game, "update", lambda command, dt: commands.append((command, dt)))
    press_everything(source)
    assert run_steps(game, source, FixedStep(), 3 * STEP) == 3
    assert [(command.fire, len(command.skills)) for command, _ in commands] == [(True, 2), (False, 0), (False, 0)]
    assert all(dt == STEP for _, dt in commands)


def test_quick_presses_survive_a_frame_without_steps(screen):
    game, source, stepper = new_game(screen), PlayerInput(), FixedStep()
    press_everything(source)
    assert run_steps(game, source, stepper, 5) == 0 and not game.player_bullets
    assert run_steps(game, source, stepper, 5) == 0
    assert run_steps(game, source, stepper, 8) == 1
    assert len(game.player_bullets) == 1 + 3 + 1 # Bắn thường, chùm, đuổi
