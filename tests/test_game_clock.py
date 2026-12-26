import pygame
import pytest

from conftest import Keys, finish_countdown
from effects import Explosion
from item import Item
from settings import *

ESC = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE)


def pause_for(game, ms):
    game.handle_event(ESC)
    assert game.game_state == "PAUSED"
    for _ in range(10):
        game.update(Keys(), ms / 10)
    game.handle_event(ESC)
    finish_countdown(game)


def test_shield_survives_pause_then_expires(game):
    game.update(Keys(pygame.K_e), 16)
    pause_for(game, SHIELD_DURATION * 5)
    game.update(Keys(), 16)
    assert game.player.is_shielded
    game.update(Keys(), SHIELD_DURATION)
    assert not game.player.is_shielded


def test_star_survives_pause_then_expires(game):
    game.items.append(Item(game.player.x, game.player.y, "STAR"))
    game.update(Keys(), 16)
    pause_for(game, INVINCIBLE_DURATION * 5)
    game.update(Keys(), 16)
    assert game.player.is_invincible
    game.update(Keys(), INVINCIBLE_DURATION)
    assert not game.player.is_invincible


@pytest.mark.parametrize("shoot, cooldown", [
    ("shoot", NORMAL_SHOOT_COOLDOWN),
    ("shoot_spread", SPREAD_COOLDOWN),
    ("shoot_homing", HOMING_COOLDOWN),
])
def test_cooldown_does_not_recover_while_paused(game, shoot, cooldown):
    game.update(Keys(), 16)
    fire = getattr(game.player, shoot)
    assert fire()
    pause_for(game, cooldown * 5)
    assert not fire()
    game.update(Keys(), cooldown)
    assert fire()


def test_item_survives_pause_then_expires(game):
    game.items.append(Item(100, 100, "HP"))
    pause_for(game, ITEM_LIFESPAN * 5)
    game.update(Keys(), 16)
    assert len(game.items) == 1
    game.update(Keys(), ITEM_LIFESPAN)
    assert game.items == []


def test_enemy_spawn_timer_stops_while_paused(game):
    game.update(Keys(), ENEMY_SPAWN_INTERVAL - 100)
    pause_for(game, ENEMY_SPAWN_INTERVAL * 5)
    game.update(Keys(), 16)
    assert game.enemies == []
    game.update(Keys(), 100)
    assert len(game.enemies) == 1


@pytest.mark.parametrize("state", ["GAME_OVER", "VICTORY"])
def test_explosion_finishes_after_match_ends(game, state):
    game.explosions.append(Explosion(500, 500, game.explosion_frames))
    game.game_state = state
    for _ in range(60):
        game.update(Keys(), 16)
    assert game.explosions == []


def test_explosion_freezes_while_paused(game):
    game.explosions.append(Explosion(500, 500, game.explosion_frames))
    game.game_state = "PAUSED"
    for _ in range(60):
        game.update(Keys(), 16)
    assert game.explosions[0].current_frame == 0
