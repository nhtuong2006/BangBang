"""Chạy giả lập nhiều trận không màn hình rồi báo cáo độ khó và chất lượng AI.

    python tools/simulate.py [số trận mỗi độ khó, mặc định 20] [seed đầu tiên]

Người chơi giả biết né đạn, giữ khoảng cách, dùng kỹ năng, nhặt vật phẩm và chết thật. Nó phản xạ
chậm và ngắm lệch như người, nhưng không phải người: hãy dùng để so sánh các mức với nhau và so
trước/sau khi chỉnh số, đừng coi tỉ lệ thắng là con số thật. Mỗi trận dùng một seed nên lặp lại được.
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

from command import DASH, HOMING, SHIELD, SPREAD, Command
from enemy import BossEnemy, KamikazeEnemy
from game_clock import game_clock
from main import Game
from settings import *

FRAME = 1000 / FPS
MATCH_LIMIT = 15 * 60 * 1000 # Trận dài hơn mức này thì dừng và tính là chưa xong
STUCK_LIMIT = 3000      # Muốn đi, hoặc đang PATROL/CHASE/SEARCH, mà không nhích quá 20px trong chừng này ms
WANDER_LIMIT = 10000    # PATROL/CHASE/SEARCH mà loanh quanh trong bán kính 60px
KIND_NAMES = {"tank": "tank thường", "sniper": "sniper", "kamikaze": "Kamikaze", "boss": "boss"}


class FakePlayer:
    """Chơi như một người tầm trung: chỉ biết những gì hiện trên màn hình và bản đồ nhỏ."""
    THINK_FRAMES = 6            # 0,1 giây mới đổi hướng một lần
    REACTION = 250              # Đạn vừa bắn ra sau chừng này ms mới để ý
    TARGET_REACTION = 450       # Địch vừa lọt vào màn hình sau chừng này ms mới bắt đầu bắn
    AIM_ERROR = 0.17
    KEEP_DISTANCE = 260
    FIRE_RANGE = 480
    DIRECTIONS = [(0, 0)] + [(math.cos(math.pi * i / 4), math.sin(math.pi * i / 4)) for i in range(8)]

    def __init__(self, rng):
        self.rng = rng
        self.frame = 0
        self.move = (0, 0)
        self.path = []
        self.goal = None
        self.next_path_frame = 0
        self.aim_error = 0
        self.first_seen = {}    # id(đạn) -> lúc bắt đầu thấy
        self.noticed = {}       # Địch -> lúc lọt vào màn hình

    def command(self, game):
        player = game.player
        if self.frame % self.THINK_FRAMES == 0:
            self.aim_error = self.rng.uniform(-self.AIM_ERROR, self.AIM_ERROR)
            self.threats = self.find_threats(game)
            self.known = [enemy for enemy in game.enemies if not enemy.is_concealed()]
            view = pygame.Rect(*game.get_camera(), WIDTH, HEIGHT)
            self.on_screen = [enemy for enemy in self.known if view.collidepoint(enemy.x, enemy.y)]
            now = game_clock.get_ticks()
            self.noticed = {enemy: self.noticed.get(enemy, now) for enemy in self.on_screen}
            self.move = self.choose_move(game)
        self.frame += 1
        skills = self.choose_skills(game)

        now = game_clock.get_ticks()
        targets = [e for e in self.on_screen if e.hp > 0 and now - self.noticed[e] >= self.TARGET_REACTION and self.distance(player, e) < self.FIRE_RANGE
                   and not any(w.rect.clipline((player.x, player.y), (e.x, e.y)) for w in game.walls)]
        if not targets:
            return Command(*self.move, skills=skills - {SPREAD, HOMING})
        target = min(targets, key=lambda e: self.distance(player, e) - (150 if isinstance(e, KamikazeEnemy) else 0))
        x, y = player.get_turret_pivot()
        aim = math.atan2(target.y - y, target.x - x) + self.aim_error
        return Command(*self.move, aim=aim, fire=True, skills=skills)

    @staticmethod
    def distance(a, b):
        return math.hypot(a.x - b.x, a.y - b.y)

    def find_threats(self, game):
        """Đạn địch ở gần mà mắt đã kịp nhận ra."""
        now, player = game_clock.get_ticks(), game.player
        near = [b for b in game.enemy_bullets if self.distance(b, player) < 420]
        self.first_seen = {id(b): self.first_seen.get(id(b), now) for b in near}
        return [b for b in near if now - self.first_seen[id(b)] >= self.REACTION]

    def time_to_hit(self, player, move, bullets):
        """Số khung hình tới lúc trúng viên đạn đầu tiên nếu cứ đi theo hướng move (inf = không trúng)."""
        soonest = math.inf
        for b in bullets:
            rx, ry = b.x - player.x, b.y - player.y
            vx, vy = b.dx - move[0] * player.speed, b.dy - move[1] * player.speed
            speed = vx * vx + vy * vy
            moment = max(0, -(rx * vx + ry * vy) / speed) if speed else 0
            if moment < 90 and math.hypot(rx + vx * moment, ry + vy * moment) < player.size // 2 + b.radius + 8:
                soonest = min(soonest, moment)
        return soonest

    def choose_move(self, game):
        player, grid = game.player, game.nav.grid(game.player.size)
        want = self.follow_goal(game)
        best, best_score = (0, 0), -math.inf
        for move in self.DIRECTIONS:
            step = (player.x + move[0] * 30, player.y + move[1] * 30)
            if move != (0, 0) and not grid.is_free(*step):
                continue
            score = 1.2 * (move[0] * want[0] + move[1] * want[1])
            hit = self.time_to_hit(player, move, self.threats)
            if hit < math.inf:
                score -= 6 - hit / 30
            for enemy in self.on_screen:
                wanted = 330 if isinstance(enemy, KamikazeEnemy) else self.KEEP_DISTANCE + enemy.size / 2 - 50
                gap = math.hypot(enemy.x - step[0], enemy.y - step[1])
                if gap < wanted:
                    score -= (wanted - gap) / 40
            if score > best_score:
                best, best_score = move, score
        return best

    def follow_goal(self, game):
        """Hướng tới vật phẩm cần nhặt, không thì tới địch gần nhất, không thì đi thăm dò."""
        player = game.player
        needed = [item for item in game.items if item.item_type == "STAR" or self.distance(item, player) < 60
                  or (item.item_type == "HP" and player.hp < 75) or (item.item_type == "MP" and player.mp < 60)]
        if needed:
            goal = min(needed, key=lambda item: self.distance(item, player))
        elif self.on_screen:
            nearest = min(self.on_screen, key=lambda e: self.distance(e, player))
            blocked = any(w.rect.clipline((player.x, player.y), (nearest.x, nearest.y)) for w in game.walls)
            if not blocked and self.distance(nearest, player) < 400:
                return (0, 0)
            goal = nearest
        elif self.known:
            goal = min(self.known, key=lambda e: self.distance(e, player))
        else:
            goal = None
        position = (player.x, player.y)
        while self.path and math.dist(position, self.path[0]) < 14:
            self.path.pop(0)
        if goal is not self.goal or not self.path or self.frame >= self.next_path_frame:
            if goal is not None or not self.path:
                grid = game.nav.grid(player.size)
                point = (goal.x, goal.y) if goal is not None else grid.random_point(self.rng)
                self.path = grid.find_path(position, point) or []
                self.next_path_frame = self.frame + 45
                self.goal = goal
        if not self.path:
            return (0, 0)
        dx, dy = self.path[0][0] - player.x, self.path[0][1] - player.y
        length = math.hypot(dx, dy) or 1
        return (dx / length, dy / length)

    def choose_skills(self, game):
        player = game.player
        skills = set()
        rammers = [e for e in self.on_screen if isinstance(e, KamikazeEnemy) and self.distance(e, player) < 170]
        hit = self.time_to_hit(player, self.move, self.threats)
        if hit < 14 or (rammers and self.distance(rammers[0], player) < 110):
            skills.add(SHIELD)
        elif rammers or hit < 24:
            skills.add(DASH)
        close = [e for e in self.on_screen if self.distance(e, player) < 320]
        if len(close) >= 2 and player.mp >= SHIELD_COST + SPREAD_COST: # Luôn để dành năng lượng cho khiên
            skills.add(SPREAD)
        elif close and player.mp >= SHIELD_COST + HOMING_COST:
            skills.add(HOMING)
        return frozenset(skills)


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
    seed, difficulty = job
    game = new_game(seed, difficulty)
    fake = FakePlayer(random.Random(seed + 1000))
    stats = collections.Counter()
    stuck, wander = StillnessWatch(20, STUCK_LIMIT), StillnessWatch(60, WANDER_LIMIT)
    keep_alive = [] # Giữ tham chiếu để id() không bị dùng lại
    known = set()
    now = 0
    while game.game_state == "PLAYING" and now < MATCH_LIMIT:
        before = {id(b) for b in game.enemy_bullets}
        camera = pygame.Rect(*game.get_camera(), WIDTH, HEIGHT) # Khung nhìn lúc địch quyết định bắn
        game.update(fake.command(game), FRAME)
        now = game_clock.get_ticks()
        for bullet in game.enemy_bullets:
            if id(bullet) not in before:
                keep_alive.append(bullet)
                # Lùi lại một bước vì đạn đã bay trong chính khung hình được bắn
                shot = copy.copy(bullet)
                shot.x, shot.y = shot.x - shot.dx, shot.y - shot.dy
                stats["shots"] += 1
                stats["shots " + bullet.shooter] += 1
                if bullet.shooter != "boss": # Boss bắn tỏa vòng nên trúng tường là bình thường
                    stats["blocked"] += path_is_blocked(shot, game.player, game.walls)
                stats["off_screen " + bullet.shooter] += not camera.collidepoint(shot.x, shot.y)
        for bot in game.enemies:
            if id(bot) not in known:
                known.add(id(bot))
                keep_alive.append(bot)
            if bot.controller is None:
                continue
            stats["state " + bot.controller.state] += 1
            wants_to_move = bot.last_command.move_x != 0 or bot.last_command.move_y != 0
            should_move = bot.controller.state in ("PATROL", "CHASE", "SEARCH")
            stuck.check(bot, wants_to_move or should_move, now)
            wander.check(bot, should_move, now)
    stats["killed"] = game.enemies_killed
    stats["won"] = game.game_state == "VICTORY"
    stats["unfinished"] = game.game_state == "PLAYING"
    stats["seconds"] = now / 1000
    stats["wave"] = game.waves.number
    for kind, amount in game.damage_taken.items():
        stats["damage " + kind] += amount
    return difficulty, seed, stats, stuck.cases, wander.cases


def measure_fps(frames=1800):
    """Thời gian tính và vẽ một khung hình khi luôn có đủ số địch của mức khó nhất, thêm cả boss đang nổi giận."""
    difficulty = list(DIFFICULTIES)[-1]
    count = DIFFICULTIES[difficulty]["max_enemies"]
    game = new_game(99, difficulty)
    game.renderer.prepare(game.walls)
    game.next_spawn_time = float("inf")
    game.spawn_enemy(BossEnemy)
    game.enemies[0].has_summoned = True
    fake = FakePlayer(random.Random(99))
    times = []
    for _ in range(frames):
        while len(game.enemies) < count + 1:
            game.spawn_enemy()
        game.player.hp = game.player.max_hp
        game.enemies[0].hp = BOSS_MAX_HP * 0.4
        command = fake.command(game)
        start = time.perf_counter()
        game.update(command, FRAME)
        game.draw()
        pygame.display.flip()
        times.append((time.perf_counter() - start) * 1000)
    times.sort()
    return count, sum(times) / len(times), times[int(len(times) * 0.99)], times[-1]


def share(part, whole):
    return f"{part / whole:.0%}" if whole else "-"


def damage_report(stats):
    amounts = {kind: stats["damage " + kind] for kind in KIND_NAMES if stats["damage " + kind]}
    return ", ".join(f"{KIND_NAMES[kind]} {share(amount, sum(amounts.values()))}" for kind, amount in amounts.items())


def main():
    matches = int(sys.argv[1]) if len(sys.argv) > 1 else 20
    first_seed = int(sys.argv[2]) if len(sys.argv) > 2 else 0

    # Đo FPS trước, khi máy chưa bận chạy các trận song song
    count, average, p99, worst = measure_fps()
    print(f"FPS với {count} bot và boss: trung bình {1000 / average:.0f} "
          f"(khung hình {average:.1f} ms, 99% dưới {p99:.1f} ms, chậm nhất {worst:.1f} ms; cần dưới {FRAME:.1f} ms)")

    levels = {name: collections.Counter() for name in DIFFICULTIES}
    stuck, wander = [], []
    jobs = [(seed, name) for name in DIFFICULTIES for seed in range(first_seed, first_seed + matches)]
    with ProcessPoolExecutor(max_workers=max(1, (os.cpu_count() or 2) // 2)) as pool:
        for difficulty, seed, stats, stuck_cases, wander_cases in pool.map(play, jobs):
            levels[difficulty] += stats
            levels[difficulty][f"wave {stats['wave']}"] += 1
            stuck += [(difficulty, seed, *case) for case in stuck_cases]
            wander += [(difficulty, seed, *case) for case in wander_cases]

    print(f"\n{matches} trận mỗi độ khó:")
    for name, level in levels.items():
        reached = " ".join(f"{level[f'wave {i}']}" for i in range(1, len(WAVES) + 1))
        minutes = level["seconds"] / 60
        damage = sum(v for k, v in level.items() if k.startswith("damage "))
        print(f"  {name:4} thắng {share(level['won'], matches):>4}  đợt trung bình {level['wave'] / matches:.1f} "
              f"(số trận dừng ở đợt 1-{len(WAVES)}: {reached})  hạ {level['killed'] / matches:.0f} địch  "
              f"{minutes / matches:.1f} phút  mất {damage / minutes:.0f} máu/phút  chưa xong {level['unfinished']}")
        print(f"       sát thương: {damage_report(level)}")

    total = sum(levels.values(), collections.Counter())
    print(f"\nSát thương chung: {damage_report(total)} (mục tiêu sniper không quá 35%)")
    off_screen = {kind: total["off_screen " + kind] for kind in KIND_NAMES if total["shots " + kind]}
    print(f"Phát bắn từ ngoài khung nhìn: {sum(off_screen.values())}/{total['shots']} (mục tiêu 0) " +
          ", ".join(f"{KIND_NAMES[kind]} {n}/{total['shots ' + kind]}" for kind, n in off_screen.items()))
    print(f"Phát bắn bị tường chắn: {share(total['blocked'], total['shots'])} (mục tiêu < 10%)")
    print(f"Bot kẹt quá {STUCK_LIMIT // 1000} giây: {len(stuck)} (mục tiêu 0) {stuck[:5]}")
    print(f"Bot loanh quanh một chỗ quá {WANDER_LIMIT // 1000} giây: {len(wander)} {wander[:5]}")
    frames = sum(v for k, v in total.items() if k.startswith("state "))
    print("Thời gian ở mỗi trạng thái:", ", ".join(
        f"{k[6:]} {v / frames:.0%}" for k, v in sorted(total.items()) if k.startswith("state ")))


if __name__ == "__main__":
    main()
