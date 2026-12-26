import math
import random

import pygame
import pytest

import main
from ai import ATTACK, CHASE, PATROL, RETREAT, SEARCH, BotBrain, World, can_see
from conftest import Keys
from enemy import EnemyTank, KamikazeEnemy, SniperEnemy
from pathfinding import NavMap
from settings import *
from wall import Wall

NORMAL = DIFFICULTIES[DEFAULT_DIFFICULTY]


@pytest.fixture
def arena(game):
    """Ván đấu không tự sinh địch và người chơi không chết giữa chừng."""
    game.next_spawn_time = float("inf")
    game.rng = random.Random(1)
    game.player.max_hp = game.player.hp = 10 ** 6
    return game


def add_bot(game, enemy_type, dx, dy=0):
    bot = enemy_type(game.player.x + dx, game.player.y + dy)
    game.enemies.append(bot)
    return bot


def run(game, ms, on_frame=lambda: None):
    for _ in range(int(ms / 16)):
        game.update(Keys(), 16)
        on_frame()


def states_during(game, bot, ms):
    seen = []
    run(game, ms, lambda: seen.append(bot.controller.state))
    return seen


def distance(a, b):
    return math.hypot(a.x - b.x, a.y - b.y)


# --- Tầm nhìn ---

def test_sees_player_in_open_field_only_within_range(arena):
    assert can_see(add_bot(arena, EnemyTank, ENEMY_SIGHT_RANGE - 10), arena.player, [])
    assert not can_see(add_bot(arena, EnemyTank, ENEMY_SIGHT_RANGE + 10), arena.player, [])


def test_sniper_sees_further(arena):
    assert can_see(add_bot(arena, SniperEnemy, 690), arena.player, [])
    assert not can_see(add_bot(arena, SniperEnemy, 710), arena.player, [])


@pytest.mark.parametrize("enemy_type", [EnemyTank, SniperEnemy, KamikazeEnemy])
def test_cannot_see_through_wall(arena, enemy_type):
    wall = Wall(1150, 800, 80, 400)
    assert not can_see(add_bot(arena, enemy_type, 350), arena.player, [wall])


def test_bush_hides_player_unless_revealed_or_very_close(arena):
    arena.player.is_hidden = True
    far, near = add_bot(arena, EnemyTank, 300), add_bot(arena, EnemyTank, BUSH_SPOT_RANGE - 10)
    run_clock_to(100)
    assert not can_see(far, arena.player, [])
    assert can_see(near, arena.player, [])
    arena.player.reveal_timer = 1000  # vừa bắn
    assert can_see(far, arena.player, [])


def run_clock_to(ms):
    from game_clock import game_clock
    game_clock.reset()
    game_clock.tick(ms)


# --- Chuyển trạng thái ---

def test_patrols_when_nothing_is_seen(arena):
    bot = add_bot(arena, EnemyTank, 1100, 600)
    start = (bot.x, bot.y)
    assert set(states_during(arena, bot, 4000)) == {PATROL}
    assert math.dist(start, (bot.x, bot.y)) > 100


def test_chases_then_attacks(arena):
    bot = add_bot(arena, EnemyTank, 500)
    states = states_during(arena, bot, 5000)
    assert states[0] == CHASE
    assert states[-1] == ATTACK
    assert PATROL not in states and SEARCH not in states


def test_moves_sideways_while_attacking(arena):
    bot = add_bot(arena, EnemyTank, 250)
    ys = []
    run(arena, 3000, lambda: ys.append(bot.y))
    assert max(ys) - min(ys) > 40
    assert bot.controller.state == ATTACK


def test_lost_player_is_searched_for_then_patrol_resumes(arena):
    bot = add_bot(arena, EnemyTank, 300)
    run(arena, 200)
    last_seen = (arena.player.x, arena.player.y)
    arena.player.x, arena.player.y = 100, 1700  # biến mất
    closest = [10 ** 6]
    states = []

    def watch():
        states.append(bot.controller.state)
        closest[0] = min(closest[0], math.dist((bot.x, bot.y), last_seen))

    run(arena, 20000, watch)
    assert states[0] == SEARCH
    assert closest[0] < 60
    assert PATROL in states
    assert set(states) == {SEARCH, PATROL}
    # Tìm khoảng 4 giây sau khi đã tới nơi (đi 300px mất khoảng 5 giây)
    assert 4000 <= states.index(PATROL) * 16 <= 11000


def test_hit_from_out_of_sight_starts_search_towards_shooter(arena):
    from bullet import Bullet

    bot = add_bot(arena, EnemyTank, 900)
    run(arena, 32)
    x = bot.x
    bullet = Bullet(bot.x - 40, bot.y, 0)  # đạn bay sang phải: người bắn ở bên trái
    arena.player_bullets.append(bullet)
    run(arena, 1500)
    assert bot.controller.state == SEARCH
    assert bot.x < x - 40


def hurt(bot):
    bot.hp = bot.max_hp * 0.25


@pytest.mark.parametrize("enemy_type", [EnemyTank, SniperEnemy])
def test_hurt_bot_hides_behind_wall_then_returns_to_fight(arena, enemy_type):
    arena.walls = [Wall(1240, 1040, 80, 300)]
    bot = add_bot(arena, enemy_type, 300, -20)
    run(arena, 100)
    hurt(bot)
    hidden = []
    states = []

    def watch():
        states.append(bot.controller.state)
        hidden.append(not can_see(bot, arena.player, arena.walls))

    run(arena, 20000, watch)
    assert states[0] == RETREAT
    assert any(h and s == RETREAT for h, s in zip(hidden, states))
    assert states.count(RETREAT) * 16 <= RETREAT_DURATION + 100
    after = states[states.index(RETREAT):]
    assert ATTACK in after
    # Chỉ rút một lần
    assert sum(a != RETREAT and b == RETREAT for a, b in zip(states, states[1:])) == 0


def test_hurt_bot_fights_on_without_cover(arena):
    bot = add_bot(arena, EnemyTank, 300)
    hurt(bot)
    assert RETREAT not in states_during(arena, bot, 2000)


def test_kamikaze_never_retreats(arena):
    arena.walls = [Wall(1240, 1040, 80, 300)]
    bot = add_bot(arena, KamikazeEnemy, 300, -20)
    hurt(bot)
    states = []
    run(arena, 3000, lambda: states.append(bot.controller.state))
    assert RETREAT not in states


def test_two_player_hits_leave_enough_health_to_retreat():
    for max_hp in (ENEMY_MAX_HP, SNIPER_MAX_HP):
        ratios = [(max_hp - n * PLAYER_BULLET_DAMAGE) / max_hp for n in range(1, 4)]
        assert any(0 < r < RETREAT_HP_RATIO for r in ratios)


# --- Bắn ---

@pytest.mark.parametrize("enemy_type, dx", [(EnemyTank, 250), (SniperEnemy, 520)])
def test_shoots_player_in_the_open(arena, enemy_type, dx):
    add_bot(arena, enemy_type, dx)
    run(arena, 8000)
    assert arena.player.hp < arena.player.max_hp


def test_does_not_shoot_before_reaction_time(arena):
    bot = add_bot(arena, EnemyTank, 250)
    bot.last_shot_time = float("-inf")
    bot.angle_rad = math.pi  # nòng đã sẵn hướng về người chơi
    run(arena, NORMAL["reaction"] - 50)
    assert bot.last_shot_time == float("-inf")
    run(arena, 600)
    assert bot.last_shot_time > 0


def test_does_not_shoot_beyond_attack_range(arena):
    bot = add_bot(arena, EnemyTank, ENEMY_ATTACK_RANGE + 150)
    bot.last_shot_time = float("-inf")
    bot.speed = 0
    run(arena, 5000)
    assert arena.enemy_bullets == []


@pytest.mark.parametrize("enemy_type", [EnemyTank, SniperEnemy])
def test_does_not_shoot_after_losing_player(arena, enemy_type):
    bot = add_bot(arena, enemy_type, 300)
    run(arena, 1000)
    arena.player.x, arena.player.y = 100, 1700
    arena.enemy_bullets.clear()
    bot.last_shot_time = float("-inf")
    fired = []
    run(arena, 5000, lambda: fired.extend(arena.enemy_bullets))
    assert fired == []


def test_does_not_shoot_when_bullet_would_clip_a_corner(arena):
    # Thấy được người chơi, nhưng viên đạn rộng 40px sẽ quẹt góc tường
    arena.walls = [Wall(1100, 1010, 80, 300)]
    bot = add_bot(arena, EnemyTank, 300)
    bot.speed = 0
    bot.last_shot_time = float("-inf")
    assert can_see(bot, arena.player, arena.walls)
    fired = []
    run(arena, 4000, lambda: fired.extend(arena.enemy_bullets))
    assert fired == []


# --- Tìm đường ---

@pytest.mark.parametrize("enemy_type", [EnemyTank, SniperEnemy, KamikazeEnemy])
def test_bot_walks_around_wall_to_last_seen_place(arena, enemy_type):
    arena.walls = [Wall(1200, 700, 80, 600)]
    bot = add_bot(arena, enemy_type, 500)
    run(arena, 16)
    bot.controller.start_search((arena.player.x, arena.player.y))
    reached = []
    run(arena, 20000, lambda: reached.append(can_see(bot, arena.player, arena.walls)))
    assert any(reached)


def test_path_is_recomputed_at_most_twice_per_second(arena, monkeypatch):
    arena.walls = [Wall(1200, 0, 80, 1500)]
    bot = add_bot(arena, EnemyTank, 500)
    run(arena, 16)
    grid = arena.nav.grid(bot.size)
    calls = []
    real = grid.find_path
    monkeypatch.setattr(grid, "find_path", lambda *a: calls.append(a) or real(*a))
    goals = iter(range(10 ** 6))

    def move_goal():  # mục tiêu nhảy lung tung buộc phải tính lại liên tục
        bot.controller.start_search((300 + next(goals) % 2 * 400, 300))

    run(arena, 5000, move_goal)
    assert 2 <= len(calls) <= 11


def test_bots_do_not_compute_paths_in_the_same_frame(arena):
    bots = [add_bot(arena, EnemyTank, 600, i * 110 - 400) for i in range(8)]
    run(arena, 16)
    assert len({bot.controller.next_path_time for bot in bots}) >= 7


def test_blocked_bot_tries_another_way_after_a_second(arena):
    bot = add_bot(arena, EnemyTank, 1100, 600)
    run(arena, 16)
    bot.controller.next_path_time = 0
    x, y = bot.x, bot.y

    def hold():
        bot.x, bot.y = x, y

    run(arena, 900, hold)
    assert bot.controller.detour is None
    run(arena, 400, hold)
    assert bot.controller.detour is not None


@pytest.mark.parametrize("seed", range(12))
def test_detour_is_never_behind_a_wall_corner(arena, seed):
    # Bị đồng đội đẩy lệch khỏi khe giữa hai bức tường: từng húc vào góc tường này hơn 3 giây
    arena.walls = main.create_walls()
    arena.rng = random.Random(seed)
    bot = EnemyTank(1450, 924)
    arena.enemies = [bot]
    run(arena, 16)
    bot.x, bot.y = 1450, 924
    bot.controller.anchor, bot.controller.anchor_time = (1450, 924), -STUCK_TIME - 100
    bot.controller.watch_for_stuck((-1, 0), World(arena.player, arena.walls, arena.nav, 16, None))
    x, y = bot.controller.detour
    steps = [(1450 + (x - 1450) * i / 50, 924 + (y - 924) * i / 50) for i in range(51)]
    assert all(arena.nav.grid(bot.size).is_free(*step) for step in steps)


# --- Không ra khỏi map, không chạm tường ---

def test_bots_stay_inside_map_and_out_of_walls(arena):
    arena.walls = main.create_walls()
    for _ in range(8):
        arena.spawn_enemy()
    game_map = pygame.Rect(0, 0, MAP_WIDTH, MAP_HEIGHT)

    def check():
        for bot in arena.enemies:
            assert game_map.contains(bot.get_rect())
            assert not bot.hits_wall(arena.walls)

    run(arena, 30000, check)


def test_ai_does_not_draw():
    source = open(main.__file__.replace("main.py", "ai.py"), encoding="utf-8").read()
    assert ".blit(" not in source and "pygame.draw" not in source


@pytest.mark.parametrize("position, goal", [
    ((1579, 1665), (1900, 1380)), ((1019, 459), (1420, 60)),
    ((1534, 776), (1500, 860)), ((1626, 1237), (2220, 660)),
])
@pytest.mark.parametrize("enemy_type", [EnemyTank, SniperEnemy])
def test_bot_never_idles_next_to_a_corner(arena, enemy_type, position, goal):
    # Các vị trí này từng làm bot đứng chờ mãi: đường thẳng tới đích lúc thông lúc không do làm tròn
    arena.walls = main.create_walls()
    arena.player.x, arena.player.y = 100, 100
    bot = enemy_type(*position)
    if bot.hits_wall(arena.walls):
        pytest.skip("xe cỡ này không đứng được ở đây")
    arena.enemies = [bot]
    run(arena, 16)
    bot.controller.goal = goal
    goals = []
    run(arena, 20000, lambda: goals.append(bot.controller.goal))
    assert any(g != goal for g in goals)  # đã tới nơi và chọn điểm khác


def test_bot_does_not_shake_in_a_narrow_corridor(arena):
    """Hai bên đều vướng thì đứng yên mà bắn, không đổi hướng liên tục từng khung hình."""
    arena.walls = main.create_walls()
    arena.player.x, arena.player.y = 1153, 1153
    bot = add_bot(arena, EnemyTank, 1331 - 1153, 959 - 1153)
    run(arena, 1000)
    turns, before = 0, 0
    for _ in range(180):
        arena.update(Keys(), 16)
        now = bot.last_command.move_y
        turns += before * now < 0
        before = now or before
    assert bot.controller.state == ATTACK
    assert turns <= 8
