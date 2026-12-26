"""Phản hồi khi mất máu: viền đỏ có hướng, cảnh báo máu thấp, bảng máu lớn."""
import math

import pygame
import pytest

import ui
from bullet import EnemyBullet
from conftest import Keys
from enemy import KamikazeEnemy
from settings import *

LEFT, TOP, RIGHT, BOTTOM = range(4)


def shoot_player(game, degrees):
    """Một viên đạn bay tới từ phía degrees (0 = bên phải, 90 = bên dưới)."""
    angle = math.radians(degrees)
    x, y = game.player.x + math.cos(angle) * 30, game.player.y + math.sin(angle) * 30
    game.enemy_bullets = [EnemyBullet(x, y, angle + math.pi)]
    game.update(Keys(), 16)


@pytest.mark.parametrize("degrees, side", [(0, RIGHT), (90, BOTTOM), (180, LEFT), (270, TOP)])
def test_edge_is_strongest_where_the_bullet_came_from(game, degrees, side):
    shoot_player(game, degrees)
    edges = game.fx.get_edge_alphas(False)
    assert game.player.hp == PLAYER_MAX_HP - ENEMY_BULLET_DAMAGE
    assert all(edges[side] > 1.8 * edges[i] > 0 for i in range(4) if i != side)


def test_kamikaze_blast_comes_from_its_side(game):
    game.enemies = [KamikazeEnemy(game.player.x - 60, game.player.y)]
    game.update(Keys(), 16)
    edges = game.fx.get_edge_alphas(False)
    assert max(edges) == edges[LEFT] > 0


def test_flash_fades_and_freezes_while_paused(game):
    shoot_player(game, 0)
    before = game.fx.get_edge_alphas(False)
    game.game_state = "PAUSED"
    game.update(Keys(), 5000)
    assert game.fx.get_edge_alphas(False) == before
    game.game_state = "PLAYING"
    game.update(Keys(), HURT_FLASH_TIME)
    assert max(game.fx.get_edge_alphas(False)) == 0


def test_blocked_hit_does_not_flash(game):
    game.player.is_shielded = True
    game.player.shield_start_time = 0
    shoot_player(game, 0)
    assert max(game.fx.get_edge_alphas(False)) == 0


def test_low_health_pulses_gently(game):
    seen = []
    for _ in range(100):
        game.fx.update(20)
        seen.append(max(game.fx.get_edge_alphas(True)))
    assert 0 < min(seen) and max(seen) - min(seen) > 40 and max(seen) < 160
    peaks = sum(a < b >= c for a, b, c in zip(seen, seen[1:], seen[2:]))
    assert 1 <= peaks <= 3  # khoảng 1 nhịp mỗi giây, không chớp gắt


def test_red_edge_shows_on_screen_only_when_health_is_low(game):
    def redness():
        game.draw()
        r, g, b, _ = game.screen.get_at((WIDTH // 2, 3))
        return r - g
    healthy = redness()
    game.player.hp = PLAYER_MAX_HP * 0.31
    assert redness() == healthy
    game.player.hp = 8
    game.fx.update(250)
    assert redness() > healthy + 15


def test_health_bar_blinks_only_when_low(game):
    def colors(hp):
        game.player.hp = hp
        found = set()
        for _ in range(60):
            found.add(ui.get_hp_color(game.player))
            game.update(Keys(), 20)
            game.player.hp = hp
        return found
    assert len(colors(50)) == 1
    assert len(colors(20)) == 2


# --- Bảng máu lớn ---

def test_lost_health_drains_slowly(game):
    game.update(Keys(), 16)
    game.damage_player(40)
    game.update(Keys(), 16)
    assert game.hud.get_trail(game.player) == PLAYER_MAX_HP
    history = []
    for _ in range(200):
        game.update(Keys(), 16)
        history.append(game.hud.get_trail(game.player))
    assert history == sorted(history, reverse=True)
    assert any(65 < value < 95 for value in history)
    assert history[-1] == game.player.hp == 60


def test_healing_and_new_match_leave_no_white_part(game):
    game.damage_player(60)
    game.update(Keys(), 16)
    game.player.hp = 100
    game.update(Keys(), 16)
    assert game.hud.get_trail(game.player) == 100
    game.damage_player(60)
    game.update(Keys(), 16)
    game.reset()
    assert game.hud.get_trail(game.player) == game.player.hp


def test_big_panel_shows_changes_in_health(game):
    def panel():
        game.hud.clear()
        game.draw()
        rect = next(r for name, r, _ in game.hud.get_panels(game) if name == "vitals")
        return pygame.image.tobytes(game.screen.subsurface(rect), "RGB")
    full = panel()
    game.player.hp -= 1
    assert panel() != full
