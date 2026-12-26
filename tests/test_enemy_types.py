import math
import random

import pytest

from command import BOOST, Command
from enemy import KamikazeEnemy, SniperEnemy
from game_clock import game_clock
from settings import *
from test_ai import add_bot, arena, distance, run
from wall import Wall


def ready_sniper(game, dx=520):
    sniper = add_bot(game, SniperEnemy, dx)
    sniper.last_shot_time = float("-inf")
    return sniper


def run_until(game, condition, limit=6000):
    for _ in range(limit // 16):
        run(game, 16)
        if condition():
            return
    pytest.fail("không xảy ra trong thời gian cho phép")


# --- Bắn tỉa ---

def test_sniper_warns_before_every_shot(arena):
    sniper = ready_sniper(arena)
    run_until(arena, lambda: sniper.locked_angle is not None)
    started = game_clock.get_ticks()
    assert arena.enemy_bullets == []
    run_until(arena, lambda: arena.enemy_bullets)
    assert SNIPER_AIM_TIME <= game_clock.get_ticks() - started <= SNIPER_AIM_TIME + 50


def test_sniper_shot_follows_the_laser_so_player_can_dodge(arena):
    sniper = ready_sniper(arena)
    run_until(arena, lambda: sniper.locked_angle is not None)
    angle, hp = sniper.locked_angle, arena.player.hp
    # 300ms sau khi thấy tia ngắm mới bắt đầu đi ngang, dùng đúng tốc độ thường của người chơi
    run(arena, 300)
    bullets = []
    for i in range(100):
        arena.player.y += PLAYER_SPEED
        run(arena, 16)
        bullets.extend(b for b in arena.enemy_bullets if b not in bullets)
        if i == 60:
            break
    assert math.atan2(bullets[0].dy, bullets[0].dx) == pytest.approx(math.atan2(math.sin(angle), math.cos(angle)))
    assert arena.player.hp == hp


def test_sniper_cancels_shot_when_player_disappears(arena):
    sniper = ready_sniper(arena)
    run_until(arena, lambda: sniper.locked_angle is not None)
    arena.walls = [Wall(1200, 0, 80, MAP_HEIGHT)]
    run(arena, 2000)
    assert sniper.locked_angle is None
    assert sniper.last_shot_time == float("-inf")


def test_sniper_bullet_is_faster_than_normal(arena):
    sniper = ready_sniper(arena)
    run_until(arena, lambda: arena.enemy_bullets)
    bullet = arena.enemy_bullets[0]
    assert math.hypot(bullet.dx, bullet.dy) == pytest.approx(SNIPER_BULLET_SPEED)
    assert SNIPER_BULLET_SPEED > BULLET_SPEED


@pytest.mark.parametrize("start", [250, 690])
def test_sniper_settles_at_preferred_distance(arena, start):
    sniper = add_bot(arena, SniperEnemy, start)
    run(arena, 12000)
    nearest, farthest = SNIPER_KEEP_DISTANCE
    assert nearest - 30 <= distance(sniper, arena.player) <= farthest + 30


def test_laser_stops_at_wall_and_is_drawn_while_aiming(arena):
    sniper = ready_sniper(arena)
    run_until(arena, lambda: sniper.locked_angle is not None)
    end = sniper.get_laser_end([Wall(700, 0, 80, MAP_HEIGHT), Wall(600, 0, 80, MAP_HEIGHT)])
    assert end[0] == pytest.approx(780, abs=2)
    arena.draw()


# --- Cảm tử ---

def test_kamikaze_boosts_only_when_close(arena):
    far = add_bot(arena, KamikazeEnemy, KAMIKAZE_BOOST_RANGE + 200)
    near = add_bot(arena, KamikazeEnemy, 0, KAMIKAZE_BOOST_RANGE - 20)
    fx, ny = far.x, near.y
    run(arena, 16)
    assert fx - far.x == pytest.approx(KAMIKAZE_SPEED)
    assert ny - near.y == pytest.approx(KAMIKAZE_BOOST_SPEED)


def test_dash_is_still_faster_than_kamikaze_boost():
    assert KAMIKAZE_SPEED < KAMIKAZE_BOOST_SPEED < PLAYER_SPEED * DASH_SPEED_MULTIPLIER


def test_kamikaze_goes_around_wall_and_explodes(arena):
    arena.walls = [Wall(1200, 700, 80, 600)]
    bot = add_bot(arena, KamikazeEnemy, 450)
    run(arena, 16)
    bot.controller.start_search((arena.player.x, arena.player.y))
    run(arena, 15000)
    assert arena.enemies == []
    assert arena.player.hp == arena.player.max_hp - KAMIKAZE_DAMAGE
