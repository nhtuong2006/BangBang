import math
import random

import pygame
import pytest

import settings
from bullet import Bullet
from command import DASH, Command
from conftest import Keys
from enemy import EnemyTank
from fx import Effects
from settings import *
from test_renderer import frame, hide, meadow
from wall import Wall


@pytest.fixture
def fx(screen):
    return Effects()


def test_particles_and_scorches_are_limited(fx):
    for i in range(200):
        fx.explosion(i, i)
    assert len(fx.particles) <= MAX_PARTICLES
    assert len(fx.scorches) <= MAX_SCORCHES


def test_everything_fades_away(fx):
    tank = EnemyTank(500, 500)
    fx.explosion(500, 500)
    fx.shot(tank, Bullet(500, 500, 0))
    fx.tank_hit(tank)
    fx.wall_hit(Bullet(500, 500, 0), [Wall(520, 400, 80, 200)])
    for _ in range(int(SCORCH_DURATION / 16) + 10):
        fx.update(16)
    assert not (fx.particles or fx.scorches or fx.flashes or fx.ghosts)
    assert fx.get_recoil(tank) == 0 and fx.get_hit_flash(tank) == 0
    assert fx.get_shake() == (0, 0)


def test_firing_makes_flash_and_recoil(game):
    game.update(Keys(firing=True), 16)
    assert len(game.fx.flashes) == 1
    assert game.fx.get_recoil(game.player) > 0


def test_spread_shot_makes_a_single_flash(game):
    game.update(Command(skills=frozenset({"spread"})), 16)
    assert len(game.player_bullets) == 3
    assert len(game.fx.flashes) == 1


def test_sparks_start_on_the_wall_surface(fx):
    fx.wall_hit(Bullet(480, 500, 0), [Wall(500, 400, 80, 200)])
    assert fx.particles
    assert all(p.x == 500 and p.y == 500 for p in fx.particles)


def test_bullet_leaving_map_makes_no_sparks(game):
    game.player_bullets = [Bullet(MAP_WIDTH - 2, 500, 0)]
    game.update(Keys(), 16)
    assert game.player_bullets == [] and game.fx.particles == []


def test_hit_enemy_flashes_white(game):
    enemy = EnemyTank(500, 500)
    game.enemies = [enemy]
    game.player_bullets = [Bullet(500, 500, 0)]
    game.update(Keys(), 16)
    assert game.fx.get_hit_flash(enemy) > 0


def test_shielded_player_neither_flashes_nor_shakes(game):
    game.player.is_shielded = True
    game.damage_player(10)
    assert game.fx.get_hit_flash(game.player) == 0
    assert game.fx.get_shake() == (0, 0)


def test_dash_leaves_ghosts(game):
    for _ in range(10):
        game.update(Command(1, 0, skills=frozenset({DASH})), 16)
    assert len(game.fx.ghosts) >= 3


def test_effects_freeze_while_paused(game):
    game.add_explosion(900, 900)
    game.fx.shot(game.player, Bullet(900, 900, 0))
    game.fx.update(20)
    game.game_state = "PAUSED"
    first = frame(game)
    for _ in range(20):
        game.update(Keys(), 16)
    assert frame(game) == first


def test_effects_continue_after_game_over(game):
    game.add_explosion(900, 900)
    game.game_state = "GAME_OVER"
    for _ in range(400):
        game.update(Keys(), 16)
    assert game.fx.particles == []


def test_shake_moves_picture_but_not_aiming(game):
    camera = game.get_camera()
    game.damage_player(10)
    game.fx.update(16)
    assert game.fx.get_shake() != (0, 0)
    assert game.get_camera() == camera


def test_shake_can_be_turned_off(fx, monkeypatch):
    import fx as fx_module
    monkeypatch.setattr(fx_module, "SCREEN_SHAKE", False)
    fx.add_shake(10)
    fx.update(16)
    assert fx.get_shake() == (0, 0)


def test_shaken_picture_never_shows_outside_the_map(game):
    game.player.x, game.player.y = 40, 40
    game.screen.fill((255, 0, 255))
    for _ in range(12):
        game.fx.add_shake(8)
        game.fx.update(16)
        game.draw()
        for x, y in [(0, 300), (500, 0), (0, 0)]:
            r, g, b = game.screen.get_at((x, y))[:3]
            assert not (r > 200 and b > 200 and g < 50)


def test_effects_do_not_touch_game_randomness(game):
    before = game.rng.getstate(), random.getstate()
    game.add_explosion(900, 900)
    game.fx.wall_hit(Bullet(480, 500, 0), [Wall(500, 400, 80, 200)])
    game.fx.update(16)
    game.draw()
    assert (game.rng.getstate(), random.getstate()) == before


def test_hitting_concealed_enemy_does_not_reveal_it(meadow):
    empty = frame(meadow)
    enemy = hide(EnemyTank(1228, 1028))
    meadow.enemies = [enemy]
    meadow.fx.tank_hit(enemy)
    assert frame(meadow) == empty


def test_new_match_starts_without_old_effects(game):
    game.add_explosion(900, 900)
    game.reset()
    assert not (game.fx.particles or game.fx.scorches)
