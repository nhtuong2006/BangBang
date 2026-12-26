"""Dựng một cảnh cố định có đủ các loại xe, đạn, vật phẩm, khiên, nổ rồi lưu thành PNG.

    python tools/screenshot.py [tên file, mặc định anh_chup.png]

Ảnh _2 là cảnh lướt, bất tử, khói tan và vết cháy. Ảnh _menu, _tam_dung, _thua, _thang là các
màn hình ngoài trận.
"""
import math
import os
import random
import sys

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "1"
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

sys.stdout.reconfigure(encoding="utf-8") # Để in được tiếng Việt khi chuyển kết quả ra file

import pygame

from bullet import Bullet, EnemyBullet, HomingBullet, SniperBullet
from command import Command
from enemy import EnemyTank, KamikazeEnemy, SniperEnemy
from item import Item
from main import Game
from settings import *


def place(tank, body_angle, aim_angle, hp_ratio=1.0):
    tank.body_angle = body_angle
    tank.angle_rad = math.radians(aim_angle)
    tank.hp = tank.max_hp * hp_ratio
    return tank


def build_scene():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    random.seed(7)
    game = Game(screen, random.Random(7))
    game.game_state = "PLAYING"

    # Người chơi chạy một đoạn để có vệt bánh xe rồi bật khiên
    player = game.player
    player.x, player.y = 560, 760
    for _ in range(70):
        game.update(Command(0, -1), 16)
    game.update(Command(skills=frozenset({"shield"})), 16)
    place(player, -90, -20)

    in_bush = place(EnemyTank(528, 428), 60, 85) # Vừa bắn nên dù ở trong bụi vẫn bị thấy
    in_bush.is_hidden = True
    in_bush.reveal_timer = float("inf")
    game.enemies = [
        in_bush,
        place(EnemyTank(295, 700), 0, 30, 0.4),
        place(SniperEnemy(820, 560), 200, 225),
        place(KamikazeEnemy(700, 760), 60 - 180, 0),
    ]
    game.player_bullets = [Bullet(652, 588, math.radians(-20)), HomingBullet(642, 680, math.radians(35))]
    game.enemy_bullets = [SniperBullet(696, 592, math.radians(168))]
    game.items = [Item(420, 760, "HP"), Item(470, 760, "MP"), Item(520, 760, "STAR")]

    game.fx.rng = random.Random(7)
    game.add_explosion(762, 433)
    advance(game, 180)
    game.fx.shot(player, Bullet(*player.get_muzzle([]), player.angle_rad))
    game.fx.shot(game.enemies[1], EnemyBullet(*game.enemies[1].get_muzzle([]), game.enemies[1].angle_rad))
    game.fx.tank_hit(game.enemies[3])
    game.fx.wall_hit(Bullet(480, 600, -math.pi / 2), game.walls)
    advance(game, 30)
    return game


def advance(game, ms):
    """Chỉ cho hiệu ứng chạy, mọi xe đứng yên."""
    for _ in range(ms // 10):
        game.update_explosions(10)
        game.fx.update(10)


def build_second_scene():
    game = build_scene()
    player = game.player
    player.is_shielded = False
    player.is_invincible = True
    advance(game, 500)
    game.add_explosion(330, 560)
    advance(game, 60)
    # Lướt sang phải
    player.x -= 90
    player.body_angle = 0
    for _ in range(18):
        player.x += PLAYER_SPEED * DASH_SPEED_MULTIPLIER
        game.fx.dash_trail(player)
        advance(game, 10)
    return game


def save(game, path):
    for _ in range(30): # Đủ để bụi cỏ mờ hẳn
        game.draw()
    pygame.image.save(game.screen, path)
    print("Đã lưu", os.path.abspath(path))


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else "anh_chup.png"
    save(build_scene(), path)
    name, extension = os.path.splitext(path)
    save(build_second_scene(), name + "_2" + extension)
    game = build_scene()
    game.end_time = END_SCREEN_DELAY
    game.score, game.enemies_killed = 230, 24
    for state, suffix in [("START_MENU", "_menu"), ("PAUSED", "_tam_dung"), ("GAME_OVER", "_thua"), ("VICTORY", "_thang")]:
        game.game_state = state
        save(game, name + suffix + extension)


if __name__ == "__main__":
    main()
