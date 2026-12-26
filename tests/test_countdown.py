"""Đếm ngược 3-2-1 khi chơi tiếp từ tạm dừng."""
import pygame
import pytest

from bullet import EnemyBullet
from command import Command
from conftest import Keys, finish_countdown
from enemy import EnemyTank
from game_clock import game_clock
from settings import *

ESC = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE)


@pytest.fixture
def counting(game):
    game.enemies = [EnemyTank(600, 600)]
    game.enemy_bullets = [EnemyBullet(700, 700, 0)]
    for _ in range(5):
        game.update(Command(1, 0), STEP)
    game.pause()
    game.resume()
    return game


def snapshot(game):
    return (game_clock.get_ticks(), game.fx.time, game.player.x, game.player.mp, [(e.x, e.y) for e in game.enemies],
            [(b.x, b.y) for b in game.enemy_bullets], len(game.player_bullets), game.rng.getstate())


def test_everything_stands_still_then_continues(counting):
    before = snapshot(counting)
    numbers = []
    for _ in range(round(RESUME_COUNTDOWN / STEP) - 2):
        counting.update(Keys(pygame.K_d, pygame.K_SPACE, firing=True), STEP)
        numbers.append(counting.get_countdown())
    assert counting.game_state == "COUNTDOWN" and snapshot(counting) == before
    assert list(dict.fromkeys(numbers)) == [3, 2, 1]
    assert numbers.count(2) == pytest.approx(60, abs=1)
    for _ in range(5):
        counting.update(Command(1, 0), STEP)
    assert counting.game_state == "PLAYING" and snapshot(counting) != before


def test_escape_goes_back_to_pause_and_starts_over(counting):
    counting.update(Command(), 1500)
    counting.handle_event(ESC)
    assert counting.game_state == "PAUSED"
    counting.handle_event(ESC)
    assert counting.get_countdown() == 3
    finish_countdown(counting)


def test_losing_focus_goes_back_to_pause(counting):
    counting.handle_event(pygame.event.Event(pygame.WINDOWMINIMIZED))
    assert counting.game_state == "PAUSED"


def test_three_ticks_and_a_go(counting, monkeypatch):
    heard = []
    monkeypatch.setattr(counting.audio, "play", lambda name, *args: heard.append(name))
    counting.pause(), counting.resume()
    heard.clear()
    counting.resume()
    for _ in range(200):
        if counting.game_state == "COUNTDOWN":
            counting.update(Command(), STEP)
    assert heard == ["ui_click"] + ["count_tick"] * 3 + ["count_go"]


def test_match_is_visible_behind_the_number(counting):
    counting.draw()
    three = pygame.image.tobytes(counting.screen, "RGB")
    counting.renderer.draw(counting)
    counting.hud.draw(counting.screen, counting)
    plain = pygame.image.tobytes(counting.screen, "RGB")
    differ = sum(a != b for a, b in zip(three[::3], plain[::3])) / (WIDTH * HEIGHT)
    assert 0 < differ < 0.05 # Chỉ con số và dòng chữ nhỏ, không phủ tối


def test_new_match_does_not_count_down(game):
    game.start()
    assert game.game_state == "PLAYING"


def test_leaving_by_the_window_button_still_records(counting):
    counting.score = 90
    counting.handle_event(pygame.event.Event(pygame.QUIT))
    assert not counting.running and counting.storage.records[DEFAULT_DIFFICULTY]["score"] == 90
