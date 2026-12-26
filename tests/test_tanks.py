"""Bốn loại tank: dữ liệu, từng kỹ năng, và đổi tank không để sót trạng thái cũ."""
import math
import os
import sys

import pygame
import pytest

import hud
from audio import BULLET_SOUNDS, KINDS, SKILL_SOUNDS
from bullet import Bullet, EnemyBullet
from command import Command
from enemy import BossEnemy, EnemyTank, KamikazeEnemy
from game_clock import game_clock
from player_input import PlayerInput
from settings import *
from tank import Tank
from tanks import SLOT_LABELS, TANK_TYPES, Skill, TankType
from ui import ICONS, get_text
from wall import Wall

FRAME = 1000 / FPS
ALL_SKILLS = [(tank, skill.skill) for tank, kind in TANK_TYPES.items() for skill in kind.skills]
NEW_TANKS = [tank for tank in TANK_TYPES if tank != DEFAULT_TANK]


@pytest.fixture
def play(game):
    """play("heavy") vào trận với tank đó. Không có địch nào tự xuất hiện."""
    def start(tank):
        game.tank = tank
        game.start()
        game.next_spawn_time = math.inf
        game.walls = []
        return game
    return start


def use(game, *skills, held=(), aim=0.0, **more):
    game.update(Command(aim=aim, skills=frozenset(skills), held=frozenset(held), **more), FRAME)


def wait(game, ms, command=Command()):
    for _ in range(math.ceil(ms / FRAME)):
        game.update(command, FRAME)


class Still:
    """Bộ não đứng yên."""
    state, sees_player = "PATROL", False

    def __init__(self):
        self.hits = 0

    def think(self, world):
        return Command()

    def on_hit(self, bullet, now):
        self.hits += 1


class Walks(Still):
    def think(self, world):
        return Command(move_y=1)


def add(game, dx, dy=0, enemy_class=EnemyTank, hp=1000, brain=Still):
    enemy = enemy_class(game.player.x + dx, game.player.y + dy)
    enemy.controller = brain()
    enemy.hp = enemy.max_hp = hp
    game.enemies.append(enemy)
    return enemy


# --- Dữ liệu ---
def test_every_tank_is_complete():
    names = [kind.name for kind in TANK_TYPES.values()]
    assert names == ["Cân Bằng", "Thiết Giáp", "Tốc Chiến", "Xạ Thủ"]
    for kind in TANK_TYPES.values():
        assert kind.description and [skill.slot for skill in kind.skills] == ["SPACE", "E", "Q", "RMB"]
        assert kind.shot_sound in KINDS
        for skill in kind.skills:
            assert skill.icon in ICONS and skill.text and skill.cost > 0 and skill.cooldown > 0
            assert skill.cost <= PLAYER_MAX_MP


def test_balanced_keeps_the_old_numbers():
    kind = TANK_TYPES["balanced"]
    assert (kind.hp, kind.speed, kind.damage, kind.cooldown, kind.bullet_speed) == (100, 2, 15, 300, 7)
    assert [(s.skill, s.cost, s.cooldown) for s in kind.skills] == [
        ("dash", DASH_COST, DASH_COOLDOWN), ("shield", SHIELD_COST, SHIELD_COOLDOWN),
        ("spread", SPREAD_COST, SPREAD_COOLDOWN), ("homing", HOMING_COST, HOMING_COOLDOWN)]


def test_slot_texts_fit(screen):
    for kind in TANK_TYPES.values():
        for skill in kind.skills:
            assert get_text(skill.label, hud.SLOT_TEXT_SIZE, WHITE).get_width() <= hud.SLOT_SIZE - 6, skill.label


def test_new_tank_needs_only_data(play, monkeypatch):
    """Ghép một tank mới từ các kỹ năng có sẵn: chơi được và HUD vẽ được ngay."""
    skills = [TANK_TYPES["heavy"].skills[0], TANK_TYPES["scout"].skills[1], TANK_TYPES["marksman"].skills[2], TANK_TYPES["balanced"].skills[3]]
    base = TANK_TYPES["scout"]
    mixed = TankType(**{**base.__dict__, "id": "mixed", "name": "Lai", "hp": 60, "skills": tuple(skills)})
    monkeypatch.setitem(TANK_TYPES, "mixed", mixed)
    game = play("mixed")
    for name in ("ram", "stealth", "pierce", "homing"):
        game.player.mp = 100
        use(game, name)
        assert game.player.used == [name]
    assert game.player.max_hp == 60
    game.draw()


@pytest.mark.parametrize("tank", TANK_TYPES)
def test_stats_reach_the_match(play, tank):
    game, kind = play(tank), TANK_TYPES[tank]
    player = game.player
    assert (player.hp, player.max_hp) == (kind.hp, kind.hp)
    x = player.x
    use(game, move_x=1)
    assert player.x - x == pytest.approx(kind.speed)
    enemy = add(game, 200)
    use(game, fire=True)
    bullet = game.player_bullets[0]
    assert math.hypot(bullet.dx, bullet.dy) == pytest.approx(kind.bullet_speed)
    wait(game, 600)
    assert enemy.hp == 1000 - kind.damage


@pytest.mark.parametrize("tank", TANK_TYPES)
def test_fire_rate(play, tank):
    game = play(tank)
    shots = 0
    for _ in range(180):
        before = set(game.player_bullets)
        use(game, fire=True)
        shots += len(set(game.player_bullets) - before)
    assert shots == pytest.approx(3000 / TANK_TYPES[tank].cooldown, abs=1.5)


def test_tanks_look_different_and_unlike_enemies(screen):
    def average(tank):
        image = tank.body_sprite.image
        return pygame.transform.average_color(image, image.get_bounding_rect(), True)[:3]

    colors = {tank: average(Tank(0, 0, tank)) for tank in TANK_TYPES}
    foes = {foe.KIND: average(foe(0, 0)) for foe in (EnemyTank, KamikazeEnemy, BossEnemy)}
    for a in NEW_TANKS:
        for name, color in [*foes.items(), *((b, colors[b]) for b in colors if b != a)]:
            assert math.dist(colors[a], color) > 40, (a, name, colors[a], color)


# --- Phím ---
@pytest.mark.parametrize("tank", TANK_TYPES)
def test_same_keys_trigger_each_tanks_own_skills(screen, tank, monkeypatch):
    source, player = PlayerInput(), Tank(0, 0, tank)
    source.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_q))
    source.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=3))
    slots = player.kind.get_slots()
    assert source.get_command(player, (0, 0)).skills == {slots["Q"], slots["RMB"]}

    monkeypatch.setattr(pygame.key, "get_pressed", lambda: type("K", (), {"__getitem__": lambda self, key: key in (pygame.K_SPACE, pygame.K_e)})())
    monkeypatch.setattr(pygame.mouse, "get_pressed", lambda: (False, False, True))
    command = source.get_command(player, (0, 0))
    assert command.skills == {slots["SPACE"], slots["E"]}
    assert slots["RMB"] in command.held


# --- Quy tắc chung của mọi kỹ năng ---
@pytest.mark.parametrize("tank, name", ALL_SKILLS)
def test_skill_spends_energy_and_cools_down(play, tank, name):
    game = play(tank)
    skill = {s.skill: s for s in TANK_TYPES[tank].skills}[name]
    player = game.player
    for _ in range(skill.charges):
        use(game, name)
        assert player.used == [name]
        use(game)
    assert player.mp == pytest.approx(100 - skill.cost * skill.charges, abs=1)
    player.mp = 100
    use(game, name)
    assert player.used == [] and player.mp > 99
    assert 0 < skill.get_remaining(player) <= skill.cooldown
    wait(game, skill.cooldown)
    assert skill.get_remaining(player) == 0
    use(game, name)
    assert player.used == [name]


@pytest.mark.parametrize("tank, name", ALL_SKILLS)
def test_skill_without_energy_only_warns(play, tank, name):
    game = play(tank)
    game.player.mp = 0
    use(game, name)
    assert game.player.used == [] and game.hud.get_warning() == name


@pytest.mark.parametrize("tank, name", ALL_SKILLS)
def test_skill_makes_a_sound_and_draws(play, tank, name, monkeypatch):
    game, heard = play(tank), []
    monkeypatch.setattr(game.audio, "play", lambda sound, ears=(1, 1): heard.append(sound))
    add(game, 200)
    use(game, name)
    assert set(heard) & {*SKILL_SOUNDS.values(), *BULLET_SOUNDS.values(), "shot_spread"}
    for _ in range(12):
        use(game, held=(name,))
        game.draw()


@pytest.mark.parametrize("tank", TANK_TYPES)
def test_other_tanks_skills_do_nothing(play, tank):
    game = play(tank)
    foreign = {name for _, name in ALL_SKILLS} - set(game.player.skills)
    use(game, *foreign)
    assert game.player.used == [] and game.player.mp == 100 and not game.player_bullets and not game.gadgets


# --- Thiết Giáp ---
def test_ram_hurts_once_and_knocks_back(play):
    game = play("heavy")
    enemy = add(game, 130)
    x = enemy.x
    use(game, "ram")
    wait(game, 1200)
    assert enemy.hp == 1000 - RAM_DAMAGE
    assert enemy.x - x == pytest.approx(RAM_KNOCKBACK, abs=6)


def test_ram_travels_towards_the_aim_and_stops_at_walls(play):
    game = play("heavy")
    x, y = game.player.x, game.player.y
    use(game, "ram", aim=math.pi / 2)
    wait(game, RAM_DURATION + 100)
    assert game.player.x == pytest.approx(x, abs=1) and game.player.y - y == pytest.approx(RAM_DISTANCE, abs=8)
    game = play("heavy")
    game.walls = [Wall(int(game.player.x) + 80, 900, 60, 200)]
    use(game, "ram")
    wait(game, 600)
    assert game.player.get_rect().right <= game.walls[0].rect.left


def test_ram_kills_a_kamikaze_before_it_blows_up(play):
    game = play("heavy")
    add(game, 200, enemy_class=KamikazeEnemy, hp=KAMIKAZE_MAX_HP)
    use(game, "ram")
    wait(game, 500)
    assert not game.enemies and game.player.hp == game.player.max_hp


def test_knocked_back_enemy_stays_out_of_walls(play):
    game = play("heavy")
    enemy = add(game, 130)
    game.walls = [Wall(int(enemy.x) + 60, 800, 80, 400)]
    use(game, "ram")
    wait(game, 800)
    assert enemy.hp < 1000 and enemy.get_rect().right <= game.walls[0].rect.left


def test_boss_is_never_knocked_back(play):
    game = play("heavy")
    boss = add(game, 200, enemy_class=BossEnemy)
    x = boss.x
    use(game, "ram")
    wait(game, 800)
    assert boss.hp == 1000 - RAM_DAMAGE and boss.x == x


def test_armor_reduces_damage_then_ends(play):
    game = play("heavy")
    use(game, "armor")
    game.damage_player(20)
    assert game.player.hp == 140 - 20 * ARMOR_DAMAGE_FACTOR
    wait(game, ARMOR_DURATION + 50)
    game.player.hp = 140
    game.damage_player(20)
    assert game.player.hp == 120


def test_blast_hits_the_whole_group_once(play):
    game = play("heavy")
    group = [add(game, 200), add(game, 230, 70), add(game, 230, -70)]
    far = add(game, 500)
    use(game, "blast")
    wait(game, 600)
    assert [enemy.hp for enemy in group] == [1000 - BLAST_DAMAGE] * 3
    assert far.hp == 1000 and not game.player_bullets
    assert all(enemy.controller.hits == 1 for enemy in group)


def test_blast_also_explodes_on_a_wall(play):
    game = play("heavy")
    game.walls = [Wall(int(game.player.x) + 150, 960, 60, 80)]
    enemy = add(game, 180, 120)
    use(game, "blast")
    wait(game, 500)
    assert enemy.hp == 1000 - BLAST_DAMAGE


def test_blast_can_kill_several_and_the_boss(play):
    game = play("heavy")
    add(game, 200, hp=10), add(game, 230, 70, hp=10), add(game, 260, enemy_class=BossEnemy, hp=10)
    use(game, "blast")
    wait(game, 600)
    assert not game.enemies and game.wreck and game.enemies_killed == 3


def test_repair_heals_over_time_and_never_overfills(play):
    game = play("heavy")
    game.player.hp = 60
    use(game, "repair")
    wait(game, REPAIR_DURATION / 2)
    assert 60 + REPAIR_AMOUNT * 0.4 < game.player.hp < 60 + REPAIR_AMOUNT * 0.6
    wait(game, REPAIR_DURATION)
    assert game.player.hp == pytest.approx(60 + REPAIR_AMOUNT)
    game = play("heavy")
    game.player.hp = 135
    use(game, "repair")
    wait(game, REPAIR_DURATION + 100)
    assert game.player.hp == 140


# --- Tốc Chiến ---
def test_two_dashes_in_a_row_but_holding_uses_one(play):
    game = play("scout")
    for _ in range(20):
        use(game, "dash2", move_x=1)
    assert game.player.charges["dash2"] == 1
    use(game)
    use(game, "dash2")
    assert game.player.charges["dash2"] == 0 and game.player.is_dashing
    use(game)
    use(game, "dash2")
    assert game.player.used == []
    wait(game, 2 * 2200)
    assert game.player.charges["dash2"] == 2 and game.player.speed == game.player.base_speed


def test_stealth_hides_until_the_first_shot(play):
    game = play("scout")
    use(game, "stealth")
    assert game.player.is_concealed()
    use(game, fire=True)
    assert not game.player.is_concealed()
    wait(game, REVEAL_DURATION + 100)
    assert not game.player.is_concealed()


def test_stealth_runs_out_and_enemies_lose_the_player(play):
    from ai import can_see
    game = play("scout")
    enemy = add(game, 300)
    assert can_see(enemy, game.player, [])
    use(game, "stealth")
    assert not can_see(enemy, game.player, [])
    wait(game, STEALTH_DURATION + 50)
    assert can_see(enemy, game.player, [])


def test_rapid_doubles_the_fire_rate_then_ends(play):
    game = play("scout")
    use(game, "rapid")
    fired = []
    for window in range(2):
        count = 0
        for _ in range(180):
            before = set(game.player_bullets)
            use(game, fire=True)
            count += len(set(game.player_bullets) - before)
        fired.append(count)
        wait(game, RAPID_DURATION)
    assert fired[0] > 1.7 * fired[1]


def test_mine_waits_until_armed_then_blows_up(play):
    game = play("scout")
    use(game, "mine")
    enemy = add(game, 60)
    wait(game, MINE_ARM_TIME - 100)
    assert enemy.hp == 1000
    wait(game, 200)
    assert enemy.hp == 1000 - MINE_DAMAGE and not game.gadgets
    assert game.player.hp == game.player.max_hp


def test_only_three_mines_and_they_expire(play):
    game = play("scout")
    for i in range(4):
        game.player.mp = 100
        game.player.x = 500 + 100 * i
        use(game, "mine")
        wait(game, 3000)
    assert [mine.x for mine in game.gadgets] == [600, 700, 800]
    wait(game, MINE_LIFESPAN)
    assert not game.gadgets


# --- Xạ Thủ ---
def test_leap_moves_away_from_the_aim(play):
    game = play("marksman")
    x, body = game.player.x, game.player.body_angle
    use(game, "leap", aim=0.0)
    wait(game, 500)
    assert x - game.player.x == pytest.approx(LEAP_DISTANCE, abs=12)
    assert game.player.body_angle == body


def travelled(game, enemy, ms):
    y = enemy.y
    wait(game, ms)
    return enemy.y - y


def test_trap_slows_enemies_only_while_inside_and_active(play):
    game = play("marksman")
    enemy = add(game, 60, -60, brain=Walks)
    normal = travelled(game, enemy, 200)
    use(game, "trap")
    assert travelled(game, enemy, 200) == pytest.approx(normal * (1 - TRAP_SLOW), rel=0.05)
    enemy.y = game.player.y + 400
    assert travelled(game, enemy, 200) == pytest.approx(normal, rel=0.05)
    enemy.controller = Still()
    enemy.x, enemy.y = game.player.x + 60, game.player.y
    wait(game, TRAP_LIFESPAN)
    enemy.controller = Walks()
    assert not game.gadgets and travelled(game, enemy, 200) == pytest.approx(normal, rel=0.05)


def test_boss_is_slowed_by_thirty_percent_at_most(play):
    game = play("marksman")
    boss = add(game, 60, enemy_class=BossEnemy)
    use(game, "trap")
    use(game)
    assert boss.slow == pytest.approx(1 - 0.3)


def test_pierce_hits_everyone_in_line_once(play):
    game = play("marksman")
    line = [add(game, 200), add(game, 300), add(game, 400, enemy_class=BossEnemy)]
    use(game, "pierce")
    wait(game, 800)
    assert [enemy.hp for enemy in line] == [1000 - PIERCE_DAMAGE] * 3


def test_charge_grows_with_time_and_fires_on_release(play):
    damages = []
    for held_for in (0, CHARGE_TIME / 2, CHARGE_TIME + 500):
        game = play("marksman")
        if held_for:
            use(game, "charge", held=("charge",))
            wait(game, held_for - FRAME, Command(aim=0.0, held=frozenset({"charge"}), fire=True))
            assert not game.player_bullets # Giữ thì chưa bắn, bắn thường cũng ngưng
            use(game)
        else:
            use(game, "charge") # Bấm nhả trong cùng một khung hình
        damages.append(game.player_bullets[0].damage)
        assert game.player.speed == game.player.base_speed
    assert damages[0] == CHARGE_DAMAGE[0] and damages[2] == CHARGE_DAMAGE[1]
    assert damages[1] == pytest.approx(sum(CHARGE_DAMAGE) / 2, abs=2)


def test_charge_cooldown_starts_when_fired(play):
    game = play("marksman")
    use(game, "charge", held=("charge",))
    wait(game, 3000, Command(aim=0.0, held=frozenset({"charge"})))
    use(game)
    assert game.player.get_remaining("charge") > 3900


# --- Đổi tank, chơi lại ---
@pytest.mark.parametrize("tank", TANK_TYPES)
@pytest.mark.parametrize("after", TANK_TYPES)
def test_restart_leaves_nothing_behind(play, tank, after):
    game = play(tank)
    names = [skill.skill for skill in TANK_TYPES[tank].skills]
    add(game, 150)
    use(game, *names, held=names)
    use(game, held=names)
    game.player.hp -= 20
    game = play(after)
    player, fresh = game.player, Tank(1000, 1000, after)
    assert player.kind.id == after and not game.gadgets and not game.player_bullets and not game.fx.rings
    ignored = {"body_sprite", "turret_sprite", "track_image"}
    assert {k: v for k, v in vars(player).items() if k not in ignored} == {k: v for k, v in vars(fresh).items() if k not in ignored}
    use(game)
    assert player.used == [] and player.get_charge() is None and not player.is_concealed()


def test_restart_keeps_the_chosen_tank(play):
    game = play("scout")
    game.game_state = "GAME_OVER"
    game.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_r))
    assert game.player.kind.id == "scout"


def test_pausing_freezes_skills_and_gadgets(play):
    game = play("heavy")
    use(game, "armor")
    left = game.player.get_active_ratio("armor")
    game.pause()
    wait(game, 6000)
    assert game.player.get_active_ratio("armor") == left
