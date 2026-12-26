"""Chạy giả lập nhiều trận không màn hình và báo cáo chất lượng AI.

    python tools/simulate.py [số trận] [số giây mỗi trận] [seed đầu tiên]

Người chơi giả đi giữa các điểm ngẫu nhiên, bắn địch nào nhìn thấy được, và được hồi máu
liên tục để trận đấu đủ dài. Mỗi trận dùng một seed riêng nên kết quả lặp lại được.
"""
import collections
import copy
import math
import os
import random
import sys
import time
from concurrent.futures import ProcessPoolExecutor

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "1"
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

sys.stdout.reconfigure(encoding="utf-8") # Để in được tiếng Việt khi chuyển kết quả ra file

import pygame

from command import Command
from game_clock import game_clock
from main import Game
from settings import *

FRAME = 1000 / FPS
STUCK_LIMIT = 3000      # Muốn đi, hoặc đang PATROL/CHASE/SEARCH, mà không nhích quá 20px trong chừng này ms
WANDER_LIMIT = 10000    # PATROL/CHASE/SEARCH mà loanh quanh trong bán kính 60px


class FakePlayer:
    def __init__(self, rng):
        self.rng = rng
        self.goal = None
        self.path = []

    def command(self, game):
        player, grid = game.player, game.nav.grid(game.player.size)
        position = (player.x, player.y)
        while self.path and math.dist(position, self.path[0]) < 6:
            self.path.pop(0)
        if not self.path:
            self.path = grid.find_path(position, grid.random_point(self.rng)) or []
        move = (0, 0)
        if self.path:
            dx, dy = self.path[0][0] - player.x, self.path[0][1] - player.y
            length = math.hypot(dx, dy) or 1
            move = (dx / length, dy / length)
        visible = [e for e in game.enemies if not e.is_concealed()
                   and math.hypot(e.x - player.x, e.y - player.y) < 500
                   and not any(w.rect.clipline(position, (e.x, e.y)) for w in game.walls)]
        if not visible:
            return Command(*move)
        target = min(visible, key=lambda e: math.hypot(e.x - player.x, e.y - player.y))
        aim = math.atan2(target.y - player.y, target.x - player.x) + self.rng.uniform(-0.15, 0.15)
        # Bắn chậm hơn hồi chiêu để giống người chơi thật và để bot sống đủ lâu
        return Command(*move, aim=aim, fire=self.rng.random() < 0.03)


def path_is_blocked(bullet, player, walls):
    """Cho viên đạn bay thử tới chỗ người chơi, xem có đụng tường trước không."""
    ghost = copy.copy(bullet)
    distance = math.hypot(ghost.x - player.x, ghost.y - player.y)
    travel = max(0, distance - player.size // 2 - ghost.radius)
    for _ in range(int(travel // ghost.speed)):
        ghost.move()
        if ghost.is_blocked(walls):
            return True
    return False


class StillnessWatch:
    """Đếm số lần một bot ở yên trong bán kính radius quá limit ms."""

    def __init__(self, radius, limit):
        self.radius, self.limit = radius, limit
        self.anchors = {}
        self.cases = []

    def check(self, bot, active, now):
        position = (bot.x, bot.y)
        anchor = self.anchors.get(id(bot))
        if not active or anchor is None or math.dist(position, anchor[0]) > self.radius:
            self.anchors[id(bot)] = [position, now, False]
        elif now - anchor[1] > self.limit and not anchor[2]:
            anchor[2] = True
            self.cases.append((type(bot).__name__, bot.controller.state, int(bot.x), int(bot.y)))


def new_game(seed, difficulty):
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    random.seed(seed)
    game = Game(screen, random.Random(seed))
    game.difficulty = difficulty
    game.game_state = "PLAYING"
    game.update(Command(), FRAME)
    return game


def play(job):
    seed, difficulty, seconds = job
    game = new_game(seed, difficulty)
    fake = FakePlayer(random.Random(seed + 1000))
    stats = collections.Counter()
    stuck, wander = StillnessWatch(20, STUCK_LIMIT), StillnessWatch(60, WANDER_LIMIT)
    keep_alive = [] # Giữ tham chiếu để id() không bị dùng lại
    known = set()
    for _ in range(int(seconds * FPS)):
        before = {id(b) for b in game.enemy_bullets}
        game.update(fake.command(game), FRAME)
        stats["damage"] += game.player.max_hp - game.player.hp
        game.player.hp = game.player.max_hp
        now = game_clock.get_ticks()
        camera = pygame.Rect(*game.get_camera(), WIDTH, HEIGHT)
        for bullet in game.enemy_bullets:
            if id(bullet) not in before:
                keep_alive.append(bullet)
                # Lùi lại một bước vì đạn đã bay trong chính khung hình được bắn
                shot = copy.copy(bullet)
                shot.x, shot.y = shot.x - shot.dx, shot.y - shot.dy
                stats["shots"] += 1
                stats["blocked"] += path_is_blocked(shot, game.player, game.walls)
                stats["off_screen"] += not camera.collidepoint(shot.x, shot.y)
        for bot in game.enemies:
            if id(bot) not in known:
                known.add(id(bot))
                keep_alive.append(bot)
            stats["state " + bot.controller.state] += 1
            wants_to_move = bot.last_command.move_x != 0 or bot.last_command.move_y != 0
            should_move = bot.controller.state in ("PATROL", "CHASE", "SEARCH")
            stuck.check(bot, wants_to_move or should_move, now)
            wander.check(bot, should_move, now)
        if game.game_state != "PLAYING":
            break
    stats["killed"] = game.enemies_killed
    stats["rammed"] = game.enemies_killed - game.score // SCORE_PER_KILL # Kamikaze tự nổ
    stats["seconds"] = now / 1000
    return difficulty, seed, game.game_state, stats, stuck.cases, wander.cases


def measure_fps(difficulty=DEFAULT_DIFFICULTY, frames=1800):
    """Thời gian tính và vẽ một khung hình khi luôn có đủ 8 bot."""
    game = new_game(99, difficulty)
    game.renderer.prepare(game.walls)
    fake = FakePlayer(random.Random(99))
    times = []
    for _ in range(frames):
        while len(game.enemies) < MAX_ENEMIES_ON_MAP:
            game.spawn_enemy()
        game.enemies_killed = 0
        game.player.hp = game.player.max_hp
        command = fake.command(game)
        start = time.perf_counter()
        game.update(command, FRAME)
        game.draw()
        pygame.display.flip()
        times.append((time.perf_counter() - start) * 1000)
    times.sort()
    return sum(times) / len(times), times[int(len(times) * 0.99)], times[-1]


def main():
    matches = int(sys.argv[1]) if len(sys.argv) > 1 else 12
    seconds = int(sys.argv[2]) if len(sys.argv) > 2 else 240
    first_seed = int(sys.argv[3]) if len(sys.argv) > 3 else 0
    names = list(DIFFICULTIES)

    # Đo FPS trước, khi máy chưa bận chạy các trận song song
    average, p99, worst = measure_fps()
    print(f"FPS với {MAX_ENEMIES_ON_MAP} bot: trung bình {1000 / average:.0f} "
          f"(khung hình {average:.1f} ms, 99% dưới {p99:.1f} ms, chậm nhất {worst:.1f} ms; cần dưới {FRAME:.1f} ms)")

    total, stuck, wander = collections.Counter(), [], []
    by_level = collections.defaultdict(collections.Counter)
    jobs = [(seed, names[seed % len(names)], seconds) for seed in range(first_seed, first_seed + matches)]
    with ProcessPoolExecutor(max_workers=max(1, min(4, (os.cpu_count() or 2) // 2))) as pool:
        for difficulty, seed, state, stats, stuck_cases, wander_cases in pool.map(play, jobs):
            print(f"  trận {seed:2} {difficulty:4} {state:8} {stats['seconds']:4.0f}s  hạ {stats['killed']:2}  "
                  f"bắn {stats['shots']:3}  vướng tường {stats['blocked']:2}  kẹt {len(stuck_cases)}")
            total += stats
            by_level[difficulty] += stats
            stuck += stuck_cases
            wander += wander_cases

    shots = max(1, total["shots"])
    print(f"Phát bắn bị tường chắn: {total['blocked']}/{total['shots']} = {total['blocked'] / shots:.1%} (mục tiêu < 10%)")
    print(f"Phát bắn từ ngoài màn hình: {total['off_screen'] / shots:.1%}")
    print(f"Bot kẹt quá {STUCK_LIMIT // 1000} giây: {len(stuck)} (mục tiêu 0) {stuck[:5]}")
    print(f"Bot loanh quanh một chỗ quá {WANDER_LIMIT // 1000} giây: {len(wander)} {wander[:5]}")
    frames = sum(v for k, v in total.items() if k.startswith("state "))
    print("Thời gian ở mỗi trạng thái:", ", ".join(
        f"{k[6:]} {v / frames:.0%}" for k, v in sorted(total.items()) if k.startswith("state ")))
    for name in names:
        level = by_level[name]
        if level["seconds"]:
            minutes = level["seconds"] / 60
            rammed = level["rammed"] * KAMIKAZE_DAMAGE
            print(f"{name}: mỗi phút địch bắn {level['shots'] / minutes:.0f} phát, người chơi giả mất "
                  f"{(level['damage'] - rammed) / minutes:.0f} máu vì đạn và {rammed / minutes:.0f} vì Kamikaze")


if __name__ == "__main__":
    main()
