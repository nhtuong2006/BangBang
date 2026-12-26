"""Tâm ngắm, chữ bay lên, địch hiện dần, toàn màn hình."""
import pygame
import pytest

from bullet import Bullet
from conftest import Keys
from enemy import EnemyTank
from item import Item
from settings import *


def hit(game, enemy):
    game.enemies = [enemy]
    enemy.controller = None
    game.player_bullets = [Bullet(enemy.x, enemy.y, 0)]
    game.update(Keys(), 16)


def texts(game):
    return [popup.text for popup in game.fx.popups]


def test_damage_number_on_hit(game):
    hit(game, EnemyTank(1300, 700))
    assert texts(game) == [str(PLAYER_BULLET_DAMAGE)]


def test_kill_shows_score(game):
    enemy = EnemyTank(1300, 700)
    enemy.hp = 1
    hit(game, enemy)
    assert f"+{SCORE_PER_KILL}" in texts(game) and game.score == SCORE_PER_KILL


def test_hitting_a_concealed_enemy_gives_no_number(game):
    from bush import Bush
    game.bushes = [Bush(1300 - 128, 700 - 128, 256, 256)]
    enemy = EnemyTank(1300, 700)
    hit(game, enemy)
    assert enemy.is_concealed() and enemy.hp < enemy.max_hp
    assert texts(game) == []


def test_player_damage_number(game):
    game.damage_player(10)
    assert texts(game) == ["-10"]
    game.player.is_invincible = True
    game.damage_player(10)
    assert texts(game) == ["-10"]


@pytest.mark.parametrize("kind, text", [("HP", "+50 máu"), ("MP", "+50 năng lượng"), ("STAR", "Bất tử")])
def test_pickup_text_and_sparkles(game, kind, text):
    game.items = [Item(game.player.x, game.player.y, kind)]
    game.update(Keys(), 16)
    assert texts(game) == [text]
    assert len(game.fx.particles) >= 8


def test_popups_rise_then_disappear_and_are_limited(game):
    for _ in range(MAX_POPUPS + 20):
        game.fx.popup(500, 500, "15", WHITE)
    assert len(game.fx.popups) == MAX_POPUPS
    game.fx.update(POPUP_TIME + 1)
    assert game.fx.popups == []


# --- Địch hiện dần ---

def test_new_enemy_fades_in(game):
    game.spawn_enemy()
    enemy, = game.enemies
    enemy.x, enemy.y = game.player.x + 200, game.player.y
    values = []
    for _ in range(12):
        game.draw()
        values.append(enemy.appear)
        game.fx.update(SPAWN_FADE_TIME // 10)
    assert values[0] == 0 and values[-1] == 1 and values == sorted(values)


def test_enemy_placed_directly_is_fully_visible(game):
    enemy = EnemyTank(1200, 1000)
    game.enemies = [enemy]
    game.draw()
    assert enemy.appear == 1


def test_fading_enemy_can_already_be_hit(game):
    game.spawn_enemy()
    enemy, = game.enemies
    enemy.x, enemy.y = game.player.x + 300, game.player.y
    hit(game, enemy)
    assert enemy.hp == enemy.max_hp - PLAYER_BULLET_DAMAGE


# --- Tâm ngắm và con trỏ ---

@pytest.mark.parametrize("state, own_crosshair", [("START_MENU", False), ("PLAYING", True), ("PAUSED", False), ("GAME_OVER", False)])
def test_crosshair_only_while_playing(game, monkeypatch, state, own_crosshair):
    visible = [True]
    monkeypatch.setattr(pygame.mouse, "set_visible", lambda value: visible.__setitem__(0, value))
    drawn = []
    monkeypatch.setattr(game.hud, "draw_crosshair", lambda screen, position: drawn.append(position))
    game.draw()
    visible[0], drawn[:] = visible[0], []
    game.game_state = state
    game.end_time = END_SCREEN_DELAY
    game.draw()
    assert visible[0] is not own_crosshair
    assert bool(drawn) is own_crosshair


# --- Toàn màn hình ---

@pytest.mark.parametrize("state", ["START_MENU", "TANK_SELECT", "PLAYING", "PAUSED", "GAME_OVER", "VICTORY"])
def test_f11_toggles_fullscreen_everywhere(game, monkeypatch, state):
    calls = []
    monkeypatch.setattr(pygame.display, "toggle_fullscreen", lambda: calls.append(1))
    game.game_state = state
    game.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_F11))
    assert calls == [1] and game.game_state == state
