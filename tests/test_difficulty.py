import math

import pygame
import pytest

from conftest import Keys
from enemy import EnemyTank
from settings import *
from test_ai import add_bot, arena, run


def press(game, key):
    game.handle_event(pygame.event.Event(pygame.KEYDOWN, key=key))


def test_default_is_medium(game):
    assert game.difficulty == "Vừa"


@pytest.mark.parametrize("key, name", [(pygame.K_1, "Dễ"), (pygame.K_2, "Vừa"), (pygame.K_3, "Khó"), (pygame.K_KP3, "Khó")])
def test_menu_keys_choose_difficulty(game, key, name):
    game.game_state = "START_MENU"
    press(game, pygame.K_3 if name != "Khó" else pygame.K_1)
    press(game, key)
    assert game.difficulty == name
    assert game.game_state == "START_MENU"


def test_difficulty_is_kept_when_replaying(game):
    game.game_state = "START_MENU"
    press(game, pygame.K_3)
    press(game, pygame.K_RETURN) # Sang màn chọn tank
    press(game, pygame.K_RETURN)
    game.game_state = "GAME_OVER"
    press(game, pygame.K_r)
    assert game.game_state == "PLAYING"
    assert game.difficulty == "Khó"


def test_number_keys_do_nothing_during_the_match(game):
    press(game, pygame.K_3)
    assert game.difficulty == "Vừa"


@pytest.mark.parametrize("name", list(DIFFICULTIES))
def test_bot_follows_chosen_difficulty(arena, name):
    arena.difficulty = name
    level = DIFFICULTIES[name]
    bot = add_bot(arena, EnemyTank, 250)
    bot.last_shot_time = float("-inf")
    bot.angle_rad = math.pi
    shots, angles = [], []

    def watch():
        if bot.last_shot_time not in shots and bot.last_shot_time > 0:
            shots.append(bot.last_shot_time)
            x, y = bot.get_turret_pivot()
            direct = math.atan2(arena.player.y - y, arena.player.x - x)
            angles.append(abs((bot.angle_rad - direct + math.pi) % (2 * math.pi) - math.pi))

    run(arena, 30000, watch)
    assert level["reaction"] <= shots[0] <= level["reaction"] + 200
    assert min(b - a for a, b in zip(shots, shots[1:])) >= level["shoot_cooldown"]
    # Cộng 2 độ cho phần xe đã dịch chuyển trong chính khung hình bắn
    assert max(angles) <= math.radians(level["aim_error"] + 2)


def test_all_levels_define_the_same_settings():
    assert all(set(level) == {"reaction", "aim_error", "shoot_cooldown", "damage", "max_enemies"} for level in DIFFICULTIES.values())
