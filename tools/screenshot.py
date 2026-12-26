"""Dựng một cảnh cố định có đủ các loại xe, đạn, vật phẩm, khiên, nổ rồi lưu thành PNG.

    python tools/screenshot.py [tên file, mặc định anh_chup.png]

Ảnh _2 là cảnh lướt, bất tử, khói tan và vết cháy. Ảnh _menu, _chon_tank, _tam_dung, _thua, _thang là các
màn hình ngoài trận. Ảnh _goc_1 tới _goc_4 là bốn góc map, _day_map là đáy map có địch quanh thanh
kỹ năng, _sap_het_mau là lúc còn 8 máu, _dong_dan là lúc đông đạn hai bên,
_hoi_lai và _hoi_thoat là bảng hỏi lại, _dem_nguoc là lúc đếm 3-2-1, _huong_dan_1 và _2 là hai trang hướng dẫn,
_giua_dot là lúc nghỉ giữa hai đợt, _tap_lai_1 và _2 là gợi ý của ván đầu tiên. _<mã map>_dong_dan, _boss và _toan_canh là cảnh đông
đạn, cảnh boss và toàn cảnh của từng map. _boss_1 tới _boss_4: boss ra mắt, sắp bắn chùm hình quạt, sắp bắn vòng
tròn lúc dưới nửa máu, và lúc chết.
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
from enemy import BossEnemy, EnemyTank, KamikazeEnemy, SniperEnemy
from game_clock import game_clock
from item import Item
from main import Game
from maps import DEFAULT_MAP, MAPS
from map_cards import draw_map
from settings import *


def place(tank, body_angle, aim_angle, hp_ratio=1.0):
    tank.body_angle = body_angle
    tank.angle_rad = math.radians(aim_angle)
    tank.hp = tank.max_hp * hp_ratio
    return tank


def build_scene(game_map=DEFAULT_MAP):
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    random.seed(7)
    game = Game(screen, random.Random(7))
    if game_map != DEFAULT_MAP:
        game.load_map(game_map)
    game.game_state = "PLAYING"
    game.waves.break_until = 0 # Không hiện chữ báo đợt 1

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


def clear_field(game):
    game.enemies, game.items, game.explosions = [], [], []
    game.player_bullets, game.enemy_bullets, game.tracks = [], [], []
    game.player.is_shielded = False
    game.player.hp, game.player.mp = game.player.max_hp, game.player.max_mp
    game.fx.clear()
    game.hud.clear()


def build_corner(corner):
    game = build_scene()
    clear_field(game)
    half = PLAYER_SIZE // 2
    game.player.x = half if corner in (1, 3) else MAP_WIDTH - half
    game.player.y = half if corner in (1, 2) else MAP_HEIGHT - half
    return game


def build_bottom():
    """Xe ở sát đáy map và lùi lên một chút, địch đứng quanh thanh kỹ năng."""
    game = build_scene()
    clear_field(game)
    game.player.x, game.player.y = 1200, 1340
    game.enemies = [place(EnemyTank(1110, 1690), 0, -60), place(SniperEnemy(1290, 1670), 200, -110),
                    place(KamikazeEnemy(880, 1640), -40, 0), place(EnemyTank(1650, 1480), 180, 200)]
    return game


def build_low_health():
    game = build_scene()
    clear_field(game)
    game.player.hp = 28
    game.update(Command(), 16)
    game.damage_player(20, math.radians(-30))
    game.update(Command(), 16)
    game.enemies = [place(EnemyTank(game.player.x + 290, game.player.y - 160), 150, 150)]
    game.enemy_bullets = [EnemyBullet(game.player.x + 170, game.player.y - 95, math.radians(150))]
    advance(game, 120)
    return game


def build_break():
    """Vừa hạ xong đợt 1: chữ báo đợt 2, đếm ngược và hồi máu."""
    game = build_scene()
    clear_field(game)
    game.player.hp, game.player.mp = 45, 20
    game.waves.queue.clear()
    game.score, game.enemies_killed = 60, 6
    game.update(Command(), 16)
    for _ in range(40):
        game.update(Command(), 16)
    return game


def build_boss(stage, game_map=None):
    """1: ra mắt, 2: báo trước chùm hình quạt, 3: vòng tròn lúc nổi giận, 4: đang nổ. Không nói rõ map thì là góc dưới Đồng Cỏ."""
    game = build_scene(game_map or DEFAULT_MAP)
    clear_field(game)
    game.waves.start(len(WAVES))
    game.waves.queue.clear()
    game.waves.total, game.waves.killed = 14, 13
    game.next_spawn_time = float("inf")
    player = game.player
    player.x, player.y = game.map.start if game_map else (1300, 1350)
    boss = BossEnemy(player.x + 250, player.y - 170) if stage != 3 else BossEnemy(player.x - 210, player.y - 190)
    if game_map: # Ô gần nhất mà boss đứng lọt và bắn tới người chơi
        grid = game.nav.grid(BOSS_SIZE)
        boss.x, boss.y = min((spot for spot in map(grid.center, grid.free_list) if math.dist(spot, (player.x, player.y)) > 230
                              and not any(wall.rect.inflate(60, 60).clipline(spot, (player.x, player.y)) for wall in game.walls)),
                             key=lambda spot: math.dist(spot, (boss.x, boss.y)))
    boss.body_angle = 120
    game.enemies = [boss]

    def play_until(condition):
        for _ in range(2000):
            if condition():
                return
            game.update(Command(), 16)
        raise RuntimeError("Cảnh boss chờ mãi không tới")

    if stage == 1:
        play_until(lambda: game_clock.get_ticks() > boss.intro_until - 700)
        return game
    boss.intro_until = boss.ready_at = 0
    if stage == 4:
        boss.hp = 1
        game.player_bullets = [Bullet(boss.x, boss.y, 0)]
        play_until(lambda: game.wreck)
        play_until(lambda: game_clock.get_ticks() - game.wreck_started > 1020)
        return game
    if stage == 3:
        boss.hp, boss.attack = 170, "ring"
        for _ in range(90): # Để khói kịp bốc lên
            game.fx.smoke(boss)
            game.fx.update(16)
    play_until(lambda: boss.locked_angle is not None)
    play_until(lambda: game_clock.get_ticks() - boss.windup_start > 480)
    if stage == 3:
        game.enemies += [place(KamikazeEnemy(player.x + 330, player.y + 120), 200, 0)]
    return game


def build_crowded(game_map=None):
    """Nhiều đạn của cả hai bên, có số sát thương, chữ nhặt đồ và một địch đang hiện dần."""
    game = build_scene(game_map or DEFAULT_MAP)
    clear_field(game)
    player, rng = game.player, random.Random(3)
    if game_map:
        player.x, player.y = game.map.start
    game.enemies = [place(EnemyTank(player.x + 330, player.y - 60), 180, 170), place(EnemyTank(player.x - 340, player.y + 60), 0, -10),
                    place(SniperEnemy(player.x + 300, player.y + 210), 220, 215), place(KamikazeEnemy(player.x - 200, player.y + 220), -50, 0),
                    place(EnemyTank(player.x + 60, player.y + 230), -90, -100), place(EnemyTank(2100, 1500), 0, 0), place(EnemyTank(300, 1700), 0, 0)]
    if game_map: # Đặt trúng tường thì dời sang ô trống gần nhất
        grid = game.nav.grid(ENEMY_SIZE)
        for enemy in game.enemies:
            enemy.x, enemy.y = grid.center(grid.nearest_cell((enemy.x, enemy.y)))
    for i in range(14):
        angle, distance = rng.uniform(0, 2 * math.pi), rng.uniform(90, 280)
        x, y = player.x + math.cos(angle) * distance, player.y + math.sin(angle) * distance
        game.player_bullets.append((HomingBullet if i % 4 == 0 else Bullet)(x, y, angle))
        angle += 0.25
        x, y = player.x + math.cos(angle) * distance, player.y + math.sin(angle) * distance
        game.enemy_bullets.append((SniperBullet if i % 4 == 0 else EnemyBullet)(x, y, angle + math.pi))
    game.fx.popup(player.x + 330, player.y - 110, "15", WHITE)
    game.fx.popup(player.x - 340, player.y + 60, "+10", (255, 216, 92), 26)
    game.fx.pickup(player.x, player.y - 20, "+50 máu", (62, 186, 84))
    game.fx.spawned(game.enemies[4])
    advance(game, 220)
    return game


def build_tutorial(stage):
    """1: vừa vào ván đầu tiên, 2: đã đi và bắn xong, đang tới gần bụi cỏ."""
    game = build_scene()
    clear_field(game)
    game.start(practice=True)
    if stage == 2:
        game.player.x, game.player.y = 1420, 900
        game.player.angle_rad = 0
        game.update(Command(fire=True), 16)
        game.player_bullets.clear()
    for _ in range(60 if stage == 2 else 5):
        game.update(Command(), 16)
    return game


def save(game, path):
    for _ in range(30): # Đủ để bụi cỏ mờ hẳn
        game.draw()
    pygame.image.save(game.screen, path)
    print("Đã lưu", os.path.abspath(path))


def save_whole_map(game_map, path):
    """Cả map kèm viền ngoài, thu nhỏ."""
    world = draw_map(MAPS[game_map])
    pygame.image.save(pygame.transform.smoothscale(world, (WIDTH, WIDTH * world.get_height() // world.get_width())), path)
    print("Đã lưu", os.path.abspath(path))


def main():
    pygame.mouse.get_pos = lambda: (690, 250) # Không có chuột thật nên đặt sẵn tâm ngắm ở đây
    path = sys.argv[1] if len(sys.argv) > 1 else "anh_chup.png"
    save(build_scene(), path)
    name, extension = os.path.splitext(path)
    save(build_second_scene(), name + "_2" + extension)
    for corner in (1, 2, 3, 4):
        save(build_corner(corner), f"{name}_goc_{corner}{extension}")
    for build, suffix in [(build_bottom, "_day_map"), (build_low_health, "_sap_het_mau"), (build_crowded, "_dong_dan"),
                          (build_break, "_giua_dot")]:
        save(build(), name + suffix + extension)
    for game_map in MAPS:
        save(build_crowded(game_map), f"{name}_{game_map}_dong_dan{extension}")
        save(build_boss(2, game_map), f"{name}_{game_map}_boss{extension}")
        save_whole_map(game_map, f"{name}_{game_map}_toan_canh{extension}")
    for stage in (1, 2, 3, 4):
        save(build_boss(stage), f"{name}_boss_{stage}{extension}")
    game = build_scene()
    game.end_time = END_SCREEN_DELAY
    game.killer = "boss"
    game.score, game.enemies_killed, game.waves.number = 230, 24, 3
    game.storage.add_result(game.difficulty, 340, 4)
    for state, suffix in [("START_MENU", "_menu"), ("TANK_SELECT", "_chon_tank"), ("PAUSED", "_tam_dung"), ("GAME_OVER", "_thua"), ("VICTORY", "_thang")]:
        game.game_state = state
        game.is_new_record = state == "VICTORY"
        save(game, name + suffix + extension)
    save_overlays(name, extension)
    for stage in (1, 2):
        save(build_tutorial(stage), f"{name}_tap_lai_{stage}{extension}")


def save_overlays(name, extension):
    """Bảng hỏi lại, đếm ngược và hai trang hướng dẫn."""
    game = build_scene()
    game.game_state = "PAUSED"
    game.ask_leave()
    save(game, name + "_hoi_lai" + extension)
    game.menu.close_overlay()
    game.resume()
    game.update(Command(), 900)
    save(game, name + "_dem_nguoc" + extension)
    game.game_state = "START_MENU"
    game.ask_quit()
    save(game, name + "_hoi_thoat" + extension)
    for page in (0, 1):
        game.menu.open_guide()
        game.menu.overlay.turn(page)
        save(game, f"{name}_huong_dan_{page + 1}{extension}")


if __name__ == "__main__":
    main()
