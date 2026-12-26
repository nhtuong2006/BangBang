"""Dựng một cảnh cố định có đủ các loại xe, đạn, vật phẩm, khiên, nổ rồi lưu thành PNG.

    python tools/screenshot.py [tên file, mặc định anh_chup.png]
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

from bullet import Bullet, HomingBullet, SniperBullet
from command import Command
from effects import Explosion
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

    game.explosions = [Explosion(762, 433, game.explosion_frames)]
    for _ in range(4):
        game.explosions[0].update(51)
    return game


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else "anh_chup.png"
    game = build_scene()
    for _ in range(30): # Đủ để bụi cỏ mờ hẳn
        game.draw()
    pygame.image.save(game.screen, path)
    print("Đã lưu", os.path.abspath(path))


if __name__ == "__main__":
    main()
