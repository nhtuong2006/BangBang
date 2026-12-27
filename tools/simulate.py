"""Chạy giả lập nhiều trận không màn hình rồi báo cáo độ khó và chất lượng AI.

    python tools/simulate.py [số trận mỗi độ khó, mặc định 20] [seed đầu tiên]
    python tools/simulate.py tanks [số trận mỗi tank, mặc định 30] [độ khó, mặc định Vừa]     so sánh các tank
    python tools/simulate.py maps [số trận mỗi tank ở mỗi map, mặc định 30] [độ khó, mặc định Vừa]   so sánh các map
    python tools/simulate.py endless [số ván mỗi tank, mặc định 13] [độ khó, mặc định Vừa]   chế độ vô tận, chọn nâng cấp ngẫu nhiên
    python tools/simulate.py upgrades [số ván mỗi tank, mặc định 6] [độ khó, mặc định Vừa]   cho sẵn từng nâng cấp để tìm cái quá mạnh

Hai cách đầu chạy ở Đồng Cỏ, hai cách cuối chia đều các map. Muốn map khác thì thêm mã hoặc tên map, ví dụ: python tools/simulate.py 20 "Sa Mạc"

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
import unicodedata
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "1"
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

sys.stdout.reconfigure(encoding="utf-8") # Để in được tiếng Việt khi chuyển kết quả ra file

import pygame

from command import DASH, HOMING, SHIELD, SPREAD, Command
from enemy import BossEnemy, KamikazeEnemy
from game_clock import game_clock
from main import Game
from maps import DEFAULT_MAP, MAPS
from settings import *
from tank import Tank
from tanks import TANK_TYPES
from upgrades import UPGRADE_TYPES

FRAME = 1000 / FPS
MATCH_LIMIT = 15 * 60 * 1000 # Trận dài hơn mức này thì dừng và tính là chưa xong
ENDLESS_LIMIT = 60 * 60 * 1000
ENDLESS_RANDOM = "random"   # Chọn bừa một thẻ sau mỗi đợt
ENDLESS_FURTHEST = 40       # Không ván nào được vượt đợt này
EARLY_WAVES, LATER_WAVE = 5, 10 # So ván có và không có một nâng cấp: tính các lần chọn sau 5 đợt đầu, xem có qua đợt 10 không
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
    AIMED_SKILLS = {SPREAD, HOMING} # Chỉ dùng khi có mục tiêu để ngắm
    held = frozenset()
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
            return Command(*self.move, skills=skills - self.AIMED_SKILLS, held=self.held)
        target = min(targets, key=lambda e: self.distance(player, e) - (150 if isinstance(e, KamikazeEnemy) else 0))
        x, y = player.get_turret_pivot()
        aim = math.atan2(target.y - y, target.x - x) + self.aim_error
        return Command(*self.move, aim=aim, fire=self.wants_fire(game), skills=skills, held=self.held)

    def wants_fire(self, game):
        return True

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
                  or (item.item_type == "HP" and player.hp < 0.75 * player.max_hp) or (item.item_type == "MP" and player.mp < 60)]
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


class HeavyPlayer(FakePlayer):
    """Lì đòn: áp sát, húc, bật giáp khi sắp dính đạn, lúc rảnh thì sửa xe."""
    KEEP_DISTANCE = 200
    AIMED_SKILLS = {"ram", "blast"}

    def choose_skills(self, game):
        player, skills = game.player, set()
        near = [e for e in self.on_screen if self.distance(e, player) < 190 + e.size / 2]
        close = [e for e in self.on_screen if self.distance(e, player) < 380]
        hit = self.time_to_hit(player, self.move, self.threats)
        if hit < 30 and (len(self.threats) >= 2 or player.hp < 0.6 * player.max_hp):
            skills.add("armor")
        if any(not isinstance(e, BossEnemy) for e in near):
            skills.add("ram")
        if player.hp < player.max_hp - REPAIR_AMOUNT and hit == math.inf:
            skills.add("repair")
        elif close and player.mp >= player.get_cost("armor") + player.get_cost("blast"):
            skills.add("blast")
        return frozenset(skills)


class ScoutPlayer(FakePlayer):
    """Chạy vòng ngoài: lướt né đạn, rải mìn trước mặt địch, ẩn thân rút lui khi yếu máu."""
    KEEP_DISTANCE = 270
    AIMED_SKILLS = {"rapid"}

    def wants_fire(self, game):
        # Đã ẩn thân thì nín bắn, trừ khi Kamikaze tới sát
        return not game.player.is_active("stealth") or any(isinstance(e, KamikazeEnemy) and self.distance(e, game.player) < 200 for e in self.on_screen)

    def choose_skills(self, game):
        player, skills = game.player, set()
        rammers = [e for e in self.on_screen if isinstance(e, KamikazeEnemy) and self.distance(e, player) < 190]
        close = [e for e in self.on_screen if self.distance(e, player) < 380]
        hit = self.time_to_hit(player, self.move, self.threats)
        if (hit < 24 or rammers) and self.move != (0, 0) and not player.is_dashing and "dash2" not in player.last_command.skills:
            skills.add("dash2")
        if player.hp < 0.45 * player.max_hp and len(close) >= 2:
            skills.add("stealth")
        elif close and player.mp >= 50:
            skills.add("rapid")
        if rammers or (any(self.distance(e, player) < 230 for e in close) and player.mp >= 60):
            skills.add("mine")
        return frozenset(skills)


class MarksmanPlayer(FakePlayer):
    """Giữ khoảng cách: bật lùi khi bị áp sát, đặt bẫy chặn đường, tích lực lúc không bị nhắm bắn."""
    KEEP_DISTANCE = 330
    AIMED_SKILLS = {"pierce", "charge"}

    def leap_dodges(self, game, hit):
        """Sắp dính đạn mà nhảy ngược hướng nòng thì thoát, và chỗ đáp không vướng tường."""
        player = game.player
        away = (-math.cos(player.angle_rad), -math.sin(player.angle_rad))
        pace = LEAP_DISTANCE / (LEAP_DURATION * FPS / 1000) / player.speed
        return (hit < 24 and self.time_to_hit(player, (away[0] * pace, away[1] * pace), self.threats) > 40
                and game.nav.grid(player.size).is_free(player.x + away[0] * LEAP_DISTANCE, player.y + away[1] * LEAP_DISTANCE))

    def choose_skills(self, game):
        player, skills = game.player, set()
        rammers = [e for e in self.on_screen if isinstance(e, KamikazeEnemy)]
        close = [e for e in self.on_screen if self.distance(e, player) < 440]
        hit = self.time_to_hit(player, self.move, self.threats)
        self.held = frozenset({"charge"}) if (player.get_charge() or 0) < 1 else frozenset()
        if any(self.distance(e, player) < 200 for e in self.on_screen) or self.leap_dodges(game, hit):
            skills.add("leap")
        if any(self.distance(e, player) < 300 for e in rammers) or (sum(self.distance(e, player) < 260 for e in close) >= 2 and player.mp >= 45):
            skills.add("trap")
        if close and player.mp >= 50:
            skills.add("pierce")
        if close and player.mp >= 45 and hit == math.inf and not any(self.distance(e, player) < 300 for e in rammers):
            skills.add("charge")
        return frozenset(skills)


PLAYERS = {"balanced": FakePlayer, "heavy": HeavyPlayer, "scout": ScoutPlayer, "marksman": MarksmanPlayer}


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


def new_game(seed, difficulty, tank=DEFAULT_TANK, map_id=DEFAULT_MAP, endless=False):
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    random.seed(seed)
    game = Game(screen, random.Random(seed))
    game.difficulty = difficulty
    if map_id != game.map.id:
        game.load_map(map_id)
    if tank != game.tank or map_id != DEFAULT_MAP:
        game.tank = tank
        game.player = Tank(*game.map.start, tank)
    if endless:
        game.endless = True
        game.reset()
    game.game_state = "PLAYING"
    game.update(Command(), FRAME)
    return game


def play(job):
    seed, difficulty, tank, map_id = job
    stats, stuck, wander = watch(new_game(seed, difficulty, tank, map_id), seed, tank)
    return difficulty, seed, stats, stuck, wander


def watch(game, seed, tank, limit=MATCH_LIMIT, after_wave=None):
    """Chơi một ván tới hết và ghi lại mọi thứ. after_wave: được gọi mỗi khi trận đấu dừng lại chờ chọn nâng cấp."""
    fake = PLAYERS.get(tank, FakePlayer)(random.Random(seed + 1000))
    stats = collections.Counter()
    stuck, wander = StillnessWatch(20, STUCK_LIMIT), StillnessWatch(60, WANDER_LIMIT)
    keep_alive = [] # Giữ tham chiếu để id() không bị dùng lại
    known = set()
    now = 0
    game.audio.skill_used = lambda skill: stats.update({"skill " + skill: 1})
    while game.game_state in ("PLAYING", "UPGRADE") and now < limit:
        if game.game_state == "UPGRADE":
            after_wave(game)
            continue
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
            stuck.check(bot, (wants_to_move or should_move) and not bot.is_rooted(), now) # Boss đứng yên để ngắm và bắn là đúng
            wander.check(bot, should_move, now)
    stats["killed"] = game.enemies_killed
    stats["won"] = game.game_state == "VICTORY"
    stats["unfinished"] = game.game_state == "PLAYING"
    stats["seconds"] = now / 1000
    stats["wave"] = game.waves.number
    for kind, amount in game.damage_taken.items():
        stats["damage " + kind] += amount
    return stats, stuck.cases, wander.cases


@dataclass
class EndlessRun:
    tank: str
    plan: object        # ENDLESS_RANDOM, hoặc các nâng cấp cho sẵn từ đầu ván
    wave: int
    seconds: float
    picks: list         # Nâng cấp đã chọn, theo thứ tự
    killer: str
    bosses: int
    stuck: int
    off_screen: int


def play_endless(job):
    """Một ván vô tận. job: (seed, độ khó, tank, map, plan). plan là các nâng cấp cho sẵn thì giữa ván không chọn gì thêm."""
    seed, difficulty, tank, map_id, plan = job
    game = new_game(seed, difficulty, tank, map_id, endless=True)
    rng, picks = random.Random(seed + 2000), []
    if plan != ENDLESS_RANDOM:
        for name in plan:
            game.player.add_upgrade(name)

    def after_wave(game):
        game.update(Command(), END_SCREEN_DELAY)
        if plan == ENDLESS_RANDOM:
            i = rng.randrange(len(game.cards))
            picks.append(game.cards[i].id)
            game.choose_upgrade(i)
        else:
            game.cards = None
            game.resume()
        game.update(Command(), RESUME_COUNTDOWN)

    stats, stuck, _ = watch(game, seed, tank, ENDLESS_LIMIT, after_wave)
    return EndlessRun(tank, plan, game.waves.number, stats["seconds"], picks, game.killer, game.bosses_killed, len(stuck),
                      sum(stats["off_screen " + kind] for kind in KIND_NAMES))


def measure_fps(map_id=DEFAULT_MAP, frames=1800):
    """Thời gian tính và vẽ một khung hình khi luôn có đủ số địch của mức khó nhất, thêm cả boss đang nổi giận."""
    difficulty = list(DIFFICULTIES)[-1]
    count = DIFFICULTIES[difficulty]["max_enemies"]
    game = new_game(99, difficulty, map_id=map_id)
    game.renderer.prepare(game.map, game.walls)
    game.next_spawn_time = float("inf")
    game.spawn_enemy(BossEnemy)
    game.enemies[0].calls_left = []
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


def measure_endless_fps(number=30, map_id=DEFAULT_MAP, frames=1800):
    """Thời gian một khung hình ở đợt rất xa: luôn đủ địch tối đa, người chơi có đủ mọi nâng cấp."""
    tank = "scout" # Bắn nhanh nhất nên nhiều đạn nhất
    game = new_game(99, list(DIFFICULTIES)[-1], tank, map_id, endless=True)
    game.renderer.prepare(game.map, game.walls)
    for name, kind in UPGRADE_TYPES.items():
        for _ in range(kind.limit):
            game.player.add_upgrade(name)
    game.waves.start(number)
    fake, times = PLAYERS[tank](random.Random(99)), []
    for _ in range(frames):
        while len(game.enemies) < ENDLESS_MAX_ENEMIES:
            game.spawn_enemy()
        game.next_spawn_time = float("inf")
        game.player.hp = game.player.max_hp
        command = fake.command(game)
        start = time.perf_counter()
        game.update(command, FRAME)
        game.draw()
        pygame.display.flip()
        times.append((time.perf_counter() - start) * 1000)
    times.sort()
    return sum(times) / len(times), times[int(len(times) * 0.99)], times[-1]


def share(part, whole):
    return f"{part / whole:.0%}" if whole else "-"


def damage_report(stats):
    amounts = {kind: stats["damage " + kind] for kind in KIND_NAMES if stats["damage " + kind]}
    return ", ".join(f"{KIND_NAMES[kind]} {share(amount, sum(amounts.values()))}" for kind, amount in amounts.items())


def compare_tanks(matches=30, difficulty=DEFAULT_DIFFICULTY, map_id=DEFAULT_MAP):
    """Cùng một loạt seed cho mọi tank. Mục tiêu: tỉ lệ thắng lệch Cân Bằng không quá 20 điểm phần trăm."""
    results = {tank: collections.Counter() for tank in TANK_TYPES}
    jobs = [(seed, difficulty, tank, map_id) for seed in range(matches) for tank in TANK_TYPES]
    stuck = 0
    with ProcessPoolExecutor(max_workers=max(1, (os.cpu_count() or 2) // 2)) as pool:
        for (_, _, tank, _), (_, _, stats, stuck_cases, _) in zip(jobs, pool.map(play, jobs)):
            results[tank] += stats
            stuck += len(stuck_cases)
    base = results[DEFAULT_TANK]["won"] / matches
    print(f"{matches} trận mỗi tank, mức {difficulty}:")
    for tank, total in results.items():
        minutes, won = total["seconds"] / 60, total["won"] / matches
        damage = sum(v for k, v in total.items() if k.startswith("damage "))
        print(f"  {TANK_TYPES[tank].name:11} thắng {won:4.0%} (lệch {100 * (won - base):+3.0f})  đợt {total['wave'] / matches:.1f}  "
              f"hạ {total['killed'] / minutes:4.1f} địch/phút  {minutes / matches:.1f} phút/trận  "
              f"mất {damage / minutes / TANK_TYPES[tank].hp:4.0%} thanh máu/phút  chưa xong {total['unfinished']}")
        print("              kỹ năng mỗi phút: " + ", ".join(
            f"{skill.label} {total['skill ' + skill.skill] / minutes:.1f}" for skill in TANK_TYPES[tank].skills))
    print(f"  Bot kẹt: {stuck}")


def compare_maps(matches=30, difficulty=DEFAULT_DIFFICULTY):
    """Mọi tank ở mọi map, cùng một loạt seed. Mục tiêu: lệch Đồng Cỏ không quá 20 điểm phần trăm, không tank nào dưới 50%."""
    results = {(map_id, tank): collections.Counter() for map_id in MAPS for tank in TANK_TYPES}
    jobs = [(seed, difficulty, tank, map_id) for seed in range(matches) for map_id, tank in results]
    with ProcessPoolExecutor(max_workers=max(1, (os.cpu_count() or 2) // 2)) as pool:
        for (_, _, tank, map_id), (_, _, stats, stuck_cases, _) in zip(jobs, pool.map(play, jobs)):
            results[map_id, tank] += stats
            results[map_id, tank]["stuck"] += len(stuck_cases)
    print(f"{matches} trận mỗi tank ở mỗi map, mức {difficulty}. Trong ngoặc là chênh lệch so với chính tank đó ở {MAPS[DEFAULT_MAP].name}:")
    for map_id, game_map in MAPS.items():
        total = sum((results[map_id, tank] for tank in TANK_TYPES), collections.Counter())
        rates = {tank: results[map_id, tank]["won"] / matches for tank in TANK_TYPES}
        columns = (f"{TANK_TYPES[tank].name} {rate:.0%} ({100 * (rate - results[DEFAULT_MAP, tank]['won'] / matches):+.0f})" for tank, rate in rates.items())
        off_screen = sum(total["off_screen " + kind] for kind in KIND_NAMES)
        print(f"  {game_map.name}: " + ", ".join(columns))
        print(f"      trung bình {sum(rates.values()) / len(rates):.0%}, {total['seconds'] / 60 / matches / len(rates):.1f} phút/trận, "
              f"bot kẹt {total['stuck']}, bắn từ ngoài khung nhìn {off_screen}/{total['shots']}, "
              f"bắn bị tường chắn {share(total['blocked'], total['shots'])}, chưa xong {total['unfinished']}")


def mean(values):
    values = list(values)
    return sum(values) / len(values) if values else 0


def run_endless(plans, matches, difficulty, map_id):
    """Mọi kế hoạch chơi cùng một loạt seed. Không nói rõ map thì chia đều các map."""
    maps = [map_id] if map_id else list(MAPS)
    jobs = [(seed, difficulty, tank, maps[seed % len(maps)], plan) for plan in plans for seed in range(matches) for tank in TANK_TYPES]
    with ProcessPoolExecutor(max_workers=max(1, (os.cpu_count() or 2) * 2 // 3)) as pool:
        return list(pool.map(play_endless, jobs))


def report_endless(matches, difficulty, map_id=None):
    average, p99, worst = measure_endless_fps(map_id=map_id or DEFAULT_MAP)
    print(f"Khung hình ở đợt 30 với {ENDLESS_MAX_ENEMIES} địch: trung bình {average:.1f} ms, 99% dưới {p99:.1f} ms, chậm nhất {worst:.1f} ms (cần 99% dưới 16 ms)")
    runs = run_endless([ENDLESS_RANDOM], matches, difficulty, map_id)
    print(f"\nVô tận, {matches} ván mỗi tank, mức {difficulty}, nâng cấp chọn ngẫu nhiên:")
    for tank, name in [(None, "Tất cả")] + [(tank, kind.name) for tank, kind in TANK_TYPES.items()]:
        group = [run for run in runs if tank in (None, run.tank)]
        waves = sorted(run.wave for run in group)
        print(f"  {name:11} tới đợt {mean(waves):4.1f} (gần nhất {waves[0]}, giữa {waves[len(waves) // 2]}, xa nhất {waves[-1]})  "
              f"{mean(run.seconds for run in group) / 60:4.1f} phút/ván  hạ {mean(run.bosses for run in group):.1f} boss")
    killers = collections.Counter(run.killer for run in runs)
    print("  Bị hạ bởi: " + ", ".join(f"{KIND_NAMES.get(kind, 'chưa xong')} {share(n, len(runs))}" for kind, n in killers.most_common()))
    print(f"  Ván vượt đợt {ENDLESS_FURTHEST}: {sum(run.wave > ENDLESS_FURTHEST for run in runs)} (mục tiêu 0)  Bot kẹt: {sum(run.stuck for run in runs)}  "
          f"Bắn từ ngoài khung nhìn: {sum(run.off_screen for run in runs)}")

    # Ván sống lâu thì nhặt được nhiều hơn, nên chỉ so các ván đã qua đợt 5 và chỉ tính những gì chọn trong 5 đợt đó
    alive = [run for run in runs if run.wave > EARLY_WAVES]
    print(f"\nTrong {len(alive)} ván qua được đợt {EARLY_WAVES}, tỉ lệ qua đợt {LATER_WAVE} khi CÓ / KHÔNG CÓ nâng cấp trong {EARLY_WAVES} lần chọn đầu:")
    for name, kind in UPGRADE_TYPES.items():
        owned = [run for run in alive if name in run.picks[:EARLY_WAVES]]
        others = [run for run in alive if name not in run.picks[:EARLY_WAVES]]
        rates = [share(sum(run.wave > LATER_WAVE for run in group), len(group)) for group in (owned, others)]
        print(f"  {kind.name:16} {rates[0]:>4} / {rates[1]:>4}   ({len(owned)} ván có, tới đợt {mean(run.wave for run in owned):.1f} / {mean(run.wave for run in others):.1f})")


def report_upgrades(matches, difficulty, map_id=None):
    """Cho sẵn một nâng cấp ở mức tối đa ngay từ đầu, giữa ván không chọn gì. Công bằng hơn cách so ván có và không có."""
    plans = [()] + [(name,) * kind.limit for name, kind in UPGRADE_TYPES.items()]
    runs = run_endless(plans, matches, difficulty, map_id)
    print(f"Mỗi nâng cấp ở mức tối đa từ đầu ván, {matches} ván mỗi tank, mức {difficulty}:")
    base = mean(run.wave for run in runs if run.plan == ())
    for plan in plans:
        group = [run for run in runs if run.plan == plan]
        waves = mean(run.wave for run in group)
        name = f"{UPGRADE_TYPES[plan[0]].name} x{len(plan)}" if plan else "Không có gì"
        extra = f"  (thêm {waves - base:+.1f} đợt, mỗi lần chọn {(waves - base) / len(plan):+.2f})" if plan else ""
        print(f"  {name:19} tới đợt {waves:4.1f}  {mean(run.seconds for run in group) / 60:4.1f} phút{extra}")


def split_map(arguments):
    """Tách mã hoặc tên map khỏi các tham số còn lại. Không ghi map thì là Đồng Cỏ."""
    names = {unicodedata.normalize("NFC", text).casefold(): game_map.id for game_map in MAPS.values() for text in (game_map.id, game_map.name)}
    rest, map_id = [], DEFAULT_MAP
    for argument in arguments:
        found = names.get(unicodedata.normalize("NFC", argument).casefold())
        if found:
            map_id = found
        else:
            rest.append(argument)
    return rest, map_id


def main():
    arguments, map_id = split_map(sys.argv[1:])
    mode = arguments.pop(0) if arguments[:1] in (["tanks"], ["maps"], ["endless"], ["upgrades"]) else None
    numbers = [text for text in arguments if text.isdigit()]
    words = [text for text in arguments if not text.isdigit()]
    if len(words) > (1 if mode else 0) or any(word not in DIFFICULTIES for word in words):
        sys.exit(f"Không hiểu: {', '.join(words)}. Các map: " + ", ".join(f"{m.id} ({m.name})" for m in MAPS.values()) + ". Các mức: " + ", ".join(DIFFICULTIES))
    if mode in ("endless", "upgrades"):
        chosen = map_id if len(arguments) < len(sys.argv) - 2 else None # Có ghi rõ map
        report, usual = (report_endless, 13) if mode == "endless" else (report_upgrades, 6)
        return report(int(numbers[0]) if numbers else usual, words[0] if words else DEFAULT_DIFFICULTY, chosen)
    if mode:
        settings = (int(numbers[0]) if numbers else 30, words[0] if words else DEFAULT_DIFFICULTY)
        if map_id != DEFAULT_MAP and mode == "tanks":
            print(f"Map {MAPS[map_id].name}")
        return compare_maps(*settings) if mode == "maps" else compare_tanks(*settings, map_id)
    matches = int(numbers[0]) if numbers else 20
    first_seed = int(numbers[1]) if len(numbers) > 1 else 0
    if map_id != DEFAULT_MAP:
        print(f"Map {MAPS[map_id].name}")

    # Đo FPS trước, khi máy chưa bận chạy các trận song song
    count, average, p99, worst = measure_fps(map_id)
    print(f"FPS với {count} bot và boss: trung bình {1000 / average:.0f} "
          f"(khung hình {average:.1f} ms, 99% dưới {p99:.1f} ms, chậm nhất {worst:.1f} ms; cần dưới {FRAME:.1f} ms)")

    levels = {name: collections.Counter() for name in DIFFICULTIES}
    stuck, wander = [], []
    jobs = [(seed, name, DEFAULT_TANK, map_id) for name in DIFFICULTIES for seed in range(first_seed, first_seed + matches)]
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
