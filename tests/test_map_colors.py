"""Đạn, xe, vật phẩm và vùng đỏ của boss phải nổi trên nền của MỌI map, không kém Đồng Cỏ quá nhiều."""
import math
import random

import pygame
import pytest

from bullet import BlastBullet, Bullet, EnemyBullet, HomingBullet, SniperBullet
from enemy import BossEnemy, EnemyTank, KamikazeEnemy, SniperEnemy
from game_clock import game_clock
from item import Item
from main import Game
from maps import DEFAULT_MAP, MAPS
from settings import *
from tank import Tank
from tanks import TANK_TYPES

PLACES = [(dx, dy) for dx in (-330, -170, 170, 330) for dy in (-120, 60, 170)]
BULLETS = [Bullet, HomingBullet, EnemyBullet, SniperBullet]
LEAST = 0.8         # Độ nổi ít nhất so với Đồng Cỏ
LEAST_TANK = 0.7    # Xe có đủ màu sáng tối nên không nền nào hợp với tất cả; bù lại xe to, có bóng đổ và thanh máu


def difference(a, b):
    """Độ khác nhau giữa hai màu, mắt nhạy với xanh lá hơn đỏ và xanh dương."""
    return math.sqrt(2 * (a[0] - b[0]) ** 2 + 4 * (a[1] - b[1]) ** 2 + 3 * (a[2] - b[2]) ** 2) / 3


def average(colors):
    colors = list(colors)
    return [sum(color[i] for color in colors) / len(colors) for i in range(3)]


def new_field(screen, name):
    """Bãi trống ở giữa một map: chỉ còn nền."""
    game = Game(screen, random.Random(1))
    game.load_map(name)
    game.reset()
    game.walls, game.bushes = [], []
    game.game_state = "PLAYING"
    return game


def measure(game, near, far):
    """Vật ở 12 chỗ khác nhau so với nền ngay xung quanh. near, far: bán kính lấy màu vật và màu nền."""
    game.renderer.draw(game)
    camera = game.get_camera()
    results = []
    for dx, dy in PLACES:
        x, y = round(game.map.start[0] + dx - camera[0]), round(game.map.start[1] + dy - camera[1])
        ring = [(x + math.cos(a) * far, y + math.sin(a) * far) for a in (math.pi * i / 12 for i in range(24))]
        around = average(game.screen.get_at((round(px), round(py))) for px, py in ring)
        body = [game.screen.get_at((x + i, y + j)) for i in range(-near, near + 1) for j in range(-near, near + 1)]
        gaps = sorted(difference(color, around) for color in body)[len(body) // 2:] # Nửa nổi nhất: bỏ các điểm nền lọt vào khung
        results.append(sum(gaps) / len(gaps))
    return sum(results) / len(results)


def put(game, make):
    return [make(game.map.start[0] + dx, game.map.start[1] + dy) for dx, dy in PLACES]


def bullet_score(screen, name, kind):
    game = new_field(screen, name)
    bullets = put(game, lambda x, y: kind(x, y, 0))
    if kind in (EnemyBullet, SniperBullet):
        game.enemy_bullets = bullets
    else:
        game.player_bullets = bullets
    return measure(game, 5, 24)


def tank_score(screen, name, make):
    game = new_field(screen, name)
    game.player.x = -3000 # Không vẽ xe người chơi, chỉ đo các xe đặt vào
    game.get_camera = lambda: (game.map.start[0] - WIDTH // 2, game.map.start[1] - HEIGHT // 2)
    game.enemies = put(game, make)
    for tank in game.enemies:
        tank.draw_warning = tank.draw_ground_warning = lambda *args: None
    return measure(game, 24, 62)


@pytest.mark.parametrize("name", [name for name in MAPS if name != DEFAULT_MAP])
class TestStandsOut:
    @pytest.mark.parametrize("kind", BULLETS, ids=lambda kind: kind.__name__)
    def test_bullets(self, screen, name, kind):
        assert bullet_score(screen, name, kind) >= LEAST * bullet_score(screen, DEFAULT_MAP, kind)

    @pytest.mark.parametrize("make", [EnemyTank, SniperEnemy, KamikazeEnemy] + [
        pytest.param(lambda x, y, tank=tank: Tank(x, y, tank), id=tank) for tank in TANK_TYPES])
    def test_tanks(self, screen, name, make):
        assert tank_score(screen, name, make) >= LEAST_TANK * min(tank_score(screen, DEFAULT_MAP, make), 56)

    @pytest.mark.parametrize("item", ["HP", "MP", "STAR"])
    def test_items(self, screen, name, item):
        def score(name):
            game = new_field(screen, name)
            game.items = put(game, lambda x, y: Item(x, y, item))
            return measure(game, 10, 34)
        assert score(name) >= LEAST * score(DEFAULT_MAP)

    def test_boss_warning(self, screen, name):
        def score(name):
            game = new_field(screen, name)
            boss = BossEnemy(game.map.start[0] - 300, game.map.start[1])
            boss.locked_angle, boss.windup_start = 0, game_clock.get_ticks()
            boss.lanes = boss.get_lanes([], 0)
            game.enemies = [boss]
            camera = game.get_camera()
            spot = (game.map.start[0] + 200 - camera[0], game.map.start[1] - camera[1])
            game.renderer.draw(game)
            lit = average(game.screen.get_at((spot[0] + i, spot[1] + j)) for i in range(-12, 13, 3) for j in range(-8, 9, 4))
            game.enemies = []
            game.renderer.draw(game)
            return difference(lit, average(game.screen.get_at((spot[0] + i, spot[1] + j)) for i in range(-12, 13, 3) for j in range(-8, 9, 4)))
        assert score(name) >= LEAST * score(DEFAULT_MAP) > 20
