"""Boss cuối đợt 5: lúc ra, hai đòn đánh, giai đoạn hai, không kẹt, lúc chết."""
import math
import random

import pygame
import pytest

import main
from ai import World, is_in_view, is_shot_clear, aim_at
from conftest import Keys
from bullet import Bullet, EnemyBullet
from enemy import BossEnemy, EnemyTank, KamikazeEnemy
from game_clock import game_clock
from pathfinding import NavMap
from settings import *
from waves import Waves

ESC = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE)
STEP = 16


@pytest.fixture
def arena(game):
    """Không tự sinh địch, người chơi không chết, đang ở đợt cuối."""
    game.next_spawn_time = float("inf")
    game.waves.start(len(WAVES))
    game.waves.queue.clear()
    game.waves.break_until = 0
    game.player.max_hp = game.player.hp = 10 ** 6
    return game


def add_boss(game, dx=280, dy=0, intro=False):
    boss = BossEnemy(game.player.x + dx, game.player.y + dy)
    if not intro:
        boss.intro_until = boss.ready_at = game_clock.get_ticks()
    game.enemies.append(boss)
    return boss


def step(game, count=1):
    for _ in range(count):
        game.update(Keys(), STEP)


def run_until(game, condition, limit=20000):
    for _ in range(limit // STEP):
        if condition():
            return game_clock.get_ticks()
        step(game)
    raise AssertionError("quá thời gian chờ")


def next_attack(game, boss):
    """Chờ boss ra đòn kế tiếp. Trả về (tên đòn, thời gian báo trước, các làn đỏ, đạn vừa bắn)."""
    start = run_until(game, lambda: boss.locked_angle is not None)
    name, lanes = boss.attack, list(boss.lanes)
    game.enemy_bullets.clear()
    end = run_until(game, lambda: game.enemy_bullets)
    return name, end - start, lanes, list(game.enemy_bullets)


# --- Lúc ra ---

def test_boss_waits_until_the_rest_of_the_wave_is_dead(screen):
    waves = Waves(random.Random(3))
    waves.start(len(WAVES))
    seen = []
    while waves.queue != ["boss"]:
        seen.append(waves.take_next([], 9))
    assert len(seen) == 13 and "boss" not in seen
    assert waves.take_next([EnemyTank(0, 0)], 9) is None
    assert waves.take_next([], 9) == "boss"


@pytest.mark.parametrize("seed", range(8))
def test_spawn_place_has_room_and_is_not_too_close(screen, seed):
    game = main.Game(screen, random.Random(seed))
    game.player.x, game.player.y = [(1000, 1000), (60, 60), (2340, 1740), (300, 1740)][seed % 4]
    game.spawn_enemy(BossEnemy)
    boss = game.enemies[0]
    assert not boss.hits_wall(game.walls)
    assert game.nav.grid(BOSS_SIZE).is_free(boss.x, boss.y)
    assert math.dist((boss.x, boss.y), (game.player.x, game.player.y)) >= MIN_SPAWN_DISTANCE


def test_intro_shakes_and_boss_neither_moves_nor_attacks(arena):
    boss = add_boss(arena, intro=True)
    start = (boss.x, boss.y)
    for _ in range(int(BOSS_INTRO_TIME // STEP) - 1):
        step(arena)
        assert boss.is_intro() and boss.locked_angle is None and not arena.enemy_bullets
        assert arena.fx.shake_power > 0
    assert (boss.x, boss.y) == start
    run_until(arena, lambda: boss.locked_angle is not None, 1500)


def test_intro_shows_warning_text(arena, monkeypatch):
    shown = []
    monkeypatch.setattr(arena.hud, "draw_boss_warning", lambda *args: shown.append(1))
    boss = add_boss(arena, intro=True)
    step(arena)
    arena.draw()
    assert shown
    shown.clear()
    boss.intro_until = 0
    arena.draw()
    assert not shown


def test_pause_freezes_the_intro(arena):
    boss = add_boss(arena, intro=True)
    step(arena, 10)
    arena.handle_event(ESC)
    step(arena, 500)
    assert boss.is_intro()


# --- Hai đòn đánh ---

def test_attacks_alternate_and_are_announced_for_800ms(arena):
    boss = add_boss(arena)
    attacks = [next_attack(arena, boss) for _ in range(4)]
    assert [name for name, *_ in attacks] == ["fan", "ring", "fan", "ring"]
    assert [len(bullets) for *_, bullets in attacks] == [5, 12, 5, 12]
    for _, warned, _, _ in attacks:
        assert BOSS_WINDUP <= warned <= BOSS_WINDUP + 2 * STEP
    assert all(bullet.shooter == "boss" for bullet in attacks[0][3])


def test_red_lanes_match_the_paths_of_the_bullets(arena):
    boss = add_boss(arena)
    for _ in range(2):
        _, _, lanes, bullets = next_attack(arena, boss)
        assert len(lanes) == len(bullets)
        for (start, end), bullet in zip(lanes, bullets):
            along = math.atan2(end[1] - start[1], end[0] - start[0])
            assert math.isclose(math.cos(along - math.atan2(bullet.dy, bullet.dx)), 1, abs_tol=1e-6)
            off = (bullet.x - start[0]) * math.sin(along) - (bullet.y - start[1]) * math.cos(along)
            assert abs(off) < 1


def test_lanes_stop_at_walls(arena):
    from wall import Wall
    boss = add_boss(arena)
    wall = Wall(boss.x + 200, boss.y - 200, 80, 400)
    lanes = boss.get_lanes([wall], 0)
    assert max(end[0] for (_, end) in lanes[:1]) <= wall.rect.left


def test_boss_stands_still_and_keeps_its_direction_while_charging(arena):
    boss = add_boss(arena)
    run_until(arena, lambda: boss.locked_angle is not None)
    place, angle = (boss.x, boss.y), boss.angle_rad
    arena.player.y += 150
    while boss.locked_angle is not None:
        assert (boss.x, boss.y) == place and boss.angle_rad == angle
        step(arena)


def dodge_exists(boss, name, distance):
    """Có góc đứng nào quanh boss, ở khoảng cách này, mà không viên nào chạm xe 80px không?"""
    boss.attack = name
    rays = boss.get_ray_angles(0)
    touch = PLAYER_SIZE // 2 + BULLET_RADIUS
    for i in range(3600):
        angle = math.radians(i / 10) if name == "ring" else math.radians(i / 10 % 48 - 24)
        x, y = math.cos(angle) * distance, math.sin(angle) * distance
        if all(math.cos(angle - ray) < 0 or abs(x * math.sin(ray) - y * math.cos(ray)) >= touch for ray in rays):
            return True
    return False


@pytest.mark.parametrize("name", ["fan", "ring"])
def test_player_can_slip_between_bullets_at_300px(arena, name):
    assert dodge_exists(add_boss(arena), name, 300)


@pytest.mark.parametrize("name", list(DIFFICULTIES))
@pytest.mark.parametrize("offset", [(5, 5), (0, 0), (-12, 3), (30, -20), (0, 60)])
def test_standing_inside_the_boss_is_not_safe(arena, name, offset):
    arena.difficulty = name
    boss = add_boss(arena, *offset)
    for attack in ("fan", "ring"): # Đạn có thể trúng hết ngay khi vừa bắn nên xét lượng máu, không chờ thấy đạn
        before = arena.player.hp
        run_until(arena, lambda: boss.attack != attack, 6000)
        assert arena.player.hp < before


def test_attack_is_cancelled_when_boss_leaves_the_screen(arena):
    boss = add_boss(arena, 380)
    run_until(arena, lambda: boss.locked_angle is not None)
    arena.player.x -= 400
    step(arena, 60)
    assert not arena.enemy_bullets


def test_boss_bullet_damage(arena):
    arena.player.max_hp = arena.player.hp = 100
    from bullet import BossBullet
    arena.enemy_bullets = [BossBullet(arena.player.x + 50, arena.player.y, math.pi)]
    step(arena)
    assert arena.player.hp == 100 - BOSS_BULLET_DAMAGE


# --- Không bị đẩy, không rút lui, không kẹt ---

def test_other_tanks_cannot_push_the_boss(arena):
    boss = add_boss(arena, 700, 0)
    others = [EnemyTank(boss.x + 40, boss.y), KamikazeEnemy(boss.x - 30, boss.y + 20)]
    arena.enemies = [others[0], boss, others[1]]
    place, before = (boss.x, boss.y), [(e.x, e.y) for e in others]
    for _ in range(50):
        arena.separate_enemies()
    assert (boss.x, boss.y) == place
    assert all((e.x, e.y) != old for e, old in zip(others, before))


def test_boss_never_retreats(arena):
    boss = add_boss(arena)
    boss.hp = 20
    seen = set()
    for _ in range(300):
        step(arena)
        seen.add(boss.controller.state)
    assert "RETREAT" not in seen


def test_boss_hunts_without_line_of_sight(arena):
    boss = add_boss(arena, 1100, 0)
    before = math.dist((boss.x, boss.y), (arena.player.x, arena.player.y))
    step(arena, 200)
    assert math.dist((boss.x, boss.y), (arena.player.x, arena.player.y)) < before - 100


@pytest.fixture(scope="module")
def real_map(screen):
    return main.create_walls()


def test_a_firing_spot_exists_wherever_the_player_can_stand(arena, real_map):
    arena.walls, nav = real_map, NavMap(real_map)
    boss = add_boss(arena)
    step(arena)
    brain, player = boss.controller, arena.player
    for cell in nav.grid(PLAYER_SIZE).free_list:
        player.x, player.y = nav.grid(PLAYER_SIZE).center(cell)
        world = World(player, real_map, nav, 0, pygame.Rect(*arena.get_camera(), WIDTH, HEIGHT))
        spot = brain.find_firing_spot(world)
        assert spot is not None, (player.x, player.y)
        boss.x, boss.y = spot
        assert is_in_view(boss, world.view) and is_shot_clear(boss, player, aim_at(boss, player)[0], real_map)


def test_firing_spot_still_works_when_boss_stops_slightly_off(arena, real_map):
    """Boss không bao giờ dừng đúng tâm ô: lệch một chút mà hết bắn được thì nó đứng yên mãi."""
    arena.walls, nav = real_map, NavMap(real_map)
    boss = add_boss(arena)
    step(arena)
    brain, player, rng = boss.controller, arena.player, random.Random(5)
    grid = nav.grid(PLAYER_SIZE)
    places = [(1320, 939), (1320, 951)]
    while len(places) < 700:
        place = (rng.randint(40, MAP_WIDTH - 40), rng.randint(40, MAP_HEIGHT - 40))
        if grid.is_free(*place):
            places.append(place)
    for player.x, player.y in places:
        world = World(player, real_map, nav, 0, pygame.Rect(*arena.get_camera(), WIDTH, HEIGHT))
        spot = brain.find_firing_spot(world)
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1), (0, 0)):
            boss.x, boss.y = spot[0] + dx, spot[1] + dy
            assert brain.can_attack(world), (player.x, player.y, spot, dx, dy)


@pytest.mark.parametrize("spot", [(420, 1740), (2180, 1740), (220, 1740), (2300, 260), (2140, 1740), (320, 320), (60, 1400), (1100, 1040)])
def test_boss_reaches_and_attacks_a_player_in_a_narrow_place(arena, real_map, spot):
    arena.walls = real_map
    arena.player.x, arena.player.y = spot
    boss = add_boss(arena, 0, 0)
    boss.x, boss.y = arena.find_open_spawn(BOSS_SIZE)
    boss.speed = 4 # Chỉ để test chạy nhanh, đường đi không đổi
    run_until(arena, lambda: boss.locked_angle is not None, 40000)


# --- Giai đoạn hai ---

def attack_gap(game, boss):
    next_attack(game, boss)
    start = game_clock.get_ticks()
    next_attack(game, boss)
    return game_clock.get_ticks() - start


def test_attacks_are_30_percent_faster_below_half_health(arena):
    boss = add_boss(arena)
    normal = attack_gap(arena, boss)
    boss.hp = boss.max_hp * 0.49
    fast = attack_gap(arena, boss)
    assert fast / normal == pytest.approx(0.7, abs=0.03)


def test_two_kamikazes_are_called_exactly_once(arena):
    boss = add_boss(arena)
    boss.hp = boss.max_hp / 2
    step(arena, 5)
    assert arena.enemies == [boss]
    boss.hp -= 1
    remaining = arena.waves.get_remaining()
    step(arena, 5)
    assert [e.KIND for e in arena.enemies] == ["boss", "kamikaze", "kamikaze"]
    assert arena.waves.get_remaining() == remaining + 2
    arena.enemies = [boss]
    step(arena, 100)
    assert arena.enemies == [boss]


def test_boss_smokes_only_when_damaged(arena):
    boss = add_boss(arena, 900, 700)
    step(arena, 40)
    assert not [p for p in arena.fx.particles if p.kind == "smoke"]
    boss.hp = 100
    step(arena, 40)
    assert [p for p in arena.fx.particles if p.kind == "smoke"]


# --- Lúc chết ---

def kill(game, boss):
    boss.hp = 1
    game.player_bullets = [Bullet(boss.x, boss.y, 0)]


def test_death_has_many_explosions_before_victory(arena):
    boss = add_boss(arena)
    arena.enemies.append(KamikazeEnemy(300, 300))
    arena.enemy_bullets = [EnemyBullet(100, 100, 0)]
    score = arena.score
    kill(arena, boss)
    step(arena)
    assert arena.enemies == [] and arena.enemy_bullets == []
    assert arena.game_state == "PLAYING" and arena.score == score + BOSS_SCORE
    blasts = []
    add = arena.add_explosion
    arena.add_explosion = lambda *args, **kw: (blasts.append(game_clock.get_ticks()), add(*args, **kw))
    start = game_clock.get_ticks()
    end = run_until(arena, lambda: arena.game_state == "VICTORY", 5000)
    assert BOSS_DEATH_TIME - 50 <= end - start <= BOSS_DEATH_TIME + 50
    assert len(set(blasts)) >= 5
    assert arena.player.hp > 0


def test_dying_together_with_the_boss_is_a_loss(arena):
    boss = add_boss(arena)
    arena.player.hp = 1
    kill(arena, boss)
    arena.enemy_bullets = [EnemyBullet(arena.player.x, arena.player.y, 0)]
    step(arena)
    assert boss.hp <= 0 and arena.game_state == "GAME_OVER"
    step(arena, 300)
    assert arena.game_state == "GAME_OVER"


def test_player_cannot_die_during_the_finale(arena):
    boss = add_boss(arena)
    arena.enemies.append(KamikazeEnemy(arena.player.x - 120, arena.player.y))
    arena.player.max_hp = arena.player.hp = 1
    kill(arena, boss)
    run_until(arena, lambda: arena.game_state != "PLAYING", 5000)
    assert arena.game_state == "VICTORY"


def test_restart_after_the_boss_is_clean(arena):
    kill(arena, add_boss(arena))
    step(arena, 3)
    arena.start()
    step(arena, 300)
    assert arena.game_state == "PLAYING" and arena.waves.number == 1


# --- Hiển thị ---

def test_boss_bar_appears_at_the_top_without_covering_counters(arena):
    names = lambda: {name: rect for name, rect, _ in arena.hud.get_panels(arena)}
    assert "boss" not in names()
    add_boss(arena)
    panels = names()
    bar = panels.pop("boss")
    assert bar.bottom <= 56 and bar.width >= 400
    assert bar.collidelist(list(panels.values())) == -1


def test_boss_has_its_own_minimap_marker_and_no_small_bar(arena, monkeypatch):
    import hud
    assert hud.get_boss_dot().get_width() > hud.get_enemy_dot().get_width()
    used = []
    real = hud.get_boss_dot
    monkeypatch.setattr(hud, "get_boss_dot", lambda: (used.append(1), real())[1])
    boss = add_boss(arena)
    monkeypatch.setattr(boss, "draw_bar", lambda *args: pytest.fail("boss không có thanh máu nhỏ"))
    arena.draw()
    assert used


def test_boss_image_is_darker_and_redder_than_a_normal_tank(arena):
    average = lambda tank: pygame.transform.average_color(tank.body_sprite.image, consider_alpha=True)
    boss, tank = average(BossEnemy(0, 0)), average(EnemyTank(0, 0))
    assert boss[0] > 1.5 * boss[1] and sum(boss[:3]) < sum(tank[:3])


def test_red_ground_is_drawn_while_charging(arena):
    boss = add_boss(arena)
    run_until(arena, lambda: boss.locked_angle is not None)
    step(arena, 25)
    camera = arena.get_camera()
    (sx, sy), (ex, ey) = boss.lanes[0]
    length = math.dist((sx, sy), (ex, ey))
    k = 130 / length
    spot = (round(sx + (ex - sx) * k - camera[0]), round(sy + (ey - sy) * k - camera[1]))
    arena.draw()
    red = arena.screen.get_at(spot)
    boss.locked_angle = None
    arena.draw()
    assert red[0] - red[1] > arena.screen.get_at(spot)[0] - arena.screen.get_at(spot)[1] + 40
