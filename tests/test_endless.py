"""Chế độ vô tận: công thức đợt địch, địch mạnh dần, boss lặp lại, khóa và mở khóa."""
import json
import random

import pygame
import pytest

import main
from conftest import Keys
from enemy import BossEnemy, EnemyTank, KamikazeEnemy, SniperEnemy
from game_clock import game_clock
from maps import DEFAULT_MAP, MAPS
from settings import *
from storage import SCORE_WITHOUT_BOSS, Storage
from test_menu import click
from test_waves import clear_wave, run
from waves import NORMAL_STRENGTH, EndlessWaves, Waves, get_endless_counts, get_endless_strength

MANY = range(1, 101)


@pytest.fixture
def path(tmp_path):
    return str(tmp_path / "save.json")


@pytest.fixture
def endless(game):
    game.storage.has_won = True
    game.choose_tank(endless=True)
    game.start()
    game.walls, game.bushes = [], []
    game.player.max_hp = game.player.hp = 10 ** 6
    return game


def key(game, code):
    game.handle_event(pygame.event.Event(pygame.KEYDOWN, key=code))


def picture(game):
    game.draw()
    return pygame.image.tobytes(game.screen, "RGB")


# --- Công thức đợt ---
def test_types_join_one_by_one_like_the_normal_mode():
    assert [set(get_endless_counts(n)) for n in range(1, 5)] == [set(wave) for wave in WAVES[:4]]


def test_boss_every_five_waves_and_only_one():
    assert [n for n in MANY if "boss" in get_endless_counts(n)] == [n for n in MANY if n % 5 == 0]
    assert all(get_endless_counts(n).get("boss", 1) == 1 for n in MANY)


def test_waves_grow_then_stop_growing():
    plain = [sum(get_endless_counts(n).values()) for n in MANY if n % 5]
    assert plain == sorted(plain) and plain[0] >= 6 and plain[-1] == ENDLESS_COUNT[2]
    assert all(count > 0 for n in MANY for count in get_endless_counts(n).values())


def test_enemies_only_get_stronger():
    levels = [get_endless_strength(n) for n in MANY]
    assert levels[0].hp == levels[0].damage == levels[0].pace == 1 and levels[0].extra_enemies == 0
    for before, after in zip(levels, levels[1:]):
        assert after.hp >= before.hp and after.damage > before.damage
        assert ENDLESS_FIRE_PACE[1] <= after.pace <= before.pace
        assert after.extra_enemies >= before.extra_enemies and after.boss_hp >= before.boss_hp
    assert [level.hp for level in levels[:5]] == [1] * 5 and levels[9].hp < levels[14].hp < levels[29].hp
    assert levels[-1].pace == ENDLESS_FIRE_PACE[1]


def test_each_boss_is_stronger_and_the_third_one_calls_twice():
    bosses = [get_endless_strength(n) for n in range(5, 41, 5)]
    assert bosses[0].boss_hp == 1 and all(b.boss_hp > a.boss_hp for a, b in zip(bosses, bosses[1:]))
    assert [len(boss.boss_calls) for boss in bosses] == [1, 1] + [2] * 6


@pytest.mark.parametrize("name", list(DIFFICULTIES))
def test_never_more_than_ten_enemies_and_two_snipers(endless, name):
    """Đợt rất xa, không hạ ai: số địch dừng đúng ở giới hạn."""
    endless.difficulty = name
    endless.waves.start(49)
    endless.waves.break_until = endless.next_spawn_time = game_clock.get_ticks()
    endless.waves.queue.sort(key=lambda kind: kind != "sniper") # Bắn tỉa đứng đầu hàng
    most = snipers = 0
    for _ in range(80):
        run(endless, 200)
        for enemy in endless.enemies:
            enemy.x, enemy.y = 1700, 900
        most = max(most, len(endless.enemies))
        snipers = max(snipers, sum(enemy.KIND == "sniper" for enemy in endless.enemies))
    assert most == ENDLESS_MAX_ENEMIES == 10 and snipers == MAX_SNIPERS == 2


def test_first_wave_keeps_the_limit_of_the_difficulty():
    waves = EndlessWaves(random.Random(1))
    assert [waves.get_max_enemies(level["max_enemies"]) for level in DIFFICULTIES.values()] == [5, 6, 8]


# --- Địch mạnh dần trong trận ---
@pytest.mark.parametrize("enemy_class", [EnemyTank, SniperEnemy, KamikazeEnemy])
def test_hp_follows_the_wave(endless, enemy_class):
    endless.waves.start(21)
    endless.spawn_enemy(enemy_class)
    enemy = endless.enemies[-1]
    assert enemy.hp == enemy.max_hp == round(enemy_class.MAX_HP * get_endless_strength(21).hp) > enemy_class.MAX_HP


def test_boss_hp_follows_its_own_number(endless):
    endless.waves.start(15)
    endless.spawn_enemy(BossEnemy)
    boss = endless.get_boss()
    assert boss.hp == boss.max_hp == round(BOSS_MAX_HP * ENDLESS_BOSS_HP_GROWTH ** 2)


def test_damage_follows_the_wave(endless):
    endless.waves.start(21)
    before = endless.player.hp
    endless.damage_player(20)
    assert before - endless.player.hp == int(20 * get_endless_strength(21).damage + 0.5) > 20


def test_shooting_pace_follows_the_wave(endless):
    endless.waves.start(21)
    endless.waves.queue = ["tank"]
    endless.next_spawn_time = 0
    run(endless, 40)
    delay = DIFFICULTIES[endless.difficulty]["shoot_cooldown"]
    assert endless.enemies[0].shoot_delay == delay * get_endless_strength(21).pace < delay


def count_calls(game, number):
    """Đánh boss của đợt number tụt máu dần tới gần hết, đếm số Kamikaze nó gọi."""
    game.waves.start(number)
    game.waves.queue.clear()
    game.spawn_enemy(BossEnemy)
    boss, calls = game.get_boss(), []
    for percent in range(100, 0, -1):
        boss.hp = boss.max_hp * percent / 100
        game.update_boss(boss)
        if len(game.enemies) > 1:
            calls.append((percent, len(game.enemies) - 1))
            game.enemies = [boss]
    return calls


def test_bosses_call_for_help(endless):
    assert count_calls(endless, 10) == [(49, BOSS_SUMMONS)]
    endless.enemies.clear()
    assert count_calls(endless, 15) == [(49, BOSS_SUMMONS), (24, BOSS_SUMMONS)]


def test_no_wave_is_the_last_one(endless):
    for number in range(1, 13):
        assert endless.waves.number == number
        endless.game_state = "PLAYING"
        clear_wave(endless)


def test_killing_the_boss_goes_on_to_the_next_wave(endless):
    endless.waves.start(5)
    endless.waves.queue.clear()
    endless.waves.break_until = 0
    endless.next_spawn_time = float("inf")
    endless.player.hp = 100
    endless.spawn_enemy(BossEnemy)
    endless.damage_enemy(endless.get_boss(), 10 ** 6)
    assert endless.wreck and endless.bosses_killed == 1
    run(endless, BOSS_DEATH_TIME + 60)
    assert endless.game_state == "UPGRADE" and endless.waves.number == 6 and not endless.wreck
    assert endless.waves.is_break(game_clock.get_ticks()) and endless.player.hp == 100 + ENDLESS_WAVE_HEAL * endless.player.kind.hp
    endless.game_state = "PLAYING"
    run(endless, ENDLESS_SPAWN_DELAY + 100) # Đợt sau vẫn ra địch bình thường
    assert endless.enemies


def test_only_dying_ends_the_match(endless):
    endless.waves.start(7)
    endless.player.hp = 0
    endless.update(Keys(), 16)
    assert endless.game_state == "GAME_OVER"


# --- Chế độ thường không đổi ---
def test_normal_mode_has_no_growth(game):
    game.start()
    assert type(game.waves) is Waves
    for number in range(1, len(WAVES) + 1):
        game.waves.start(number)
        assert game.waves.strength is NORMAL_STRENGTH
        assert [game.waves.get_max_enemies(level["max_enemies"]) for level in DIFFICULTIES.values()] == [5, 6, 8]
    game.spawn_enemy(BossEnemy)
    assert game.get_boss().max_hp == BOSS_MAX_HP


# --- Vào chế độ vô tận ---
def test_mode_is_kept_when_playing_again_and_left_at_the_menu(endless):
    for restart in (endless.start, endless.restart):
        endless.waves.start(8)
        restart()
        assert type(endless.waves) is EndlessWaves and endless.waves.number == 1
    endless.go_to_menu()
    endless.choose_tank()
    endless.start()
    assert type(endless.waves) is Waves


def test_hud_shows_the_wave_without_a_total(endless, game):
    endless.waves.start(12)
    assert endless.waves.get_label() == "12"
    assert Waves(random.Random(1)).get_label() == "1/5"
    first = picture(endless)
    endless.waves.number = 13
    assert picture(endless) != first


def test_crash_report_names_the_mode(endless):
    assert "vô tận" in endless.describe_match()
    endless.go_to_menu()
    endless.choose_tank()
    endless.start()
    assert "vô tận" not in endless.describe_match()


def test_endless_result_does_not_touch_the_normal_records(endless):
    endless.score, endless.waves.number = 900, 9
    endless.player.hp = 0
    endless.update(Keys(), 16)
    assert endless.storage.records == Storage().records and not endless.is_new_record


# --- Khóa ---
def test_locked_until_the_first_win(game):
    game.game_state = "START_MENU"
    for enter in (lambda: click(game, "Vô tận"), lambda: key(game, pygame.K_v)):
        enter()
        assert game.game_state == "START_MENU"
    locked = picture(game)
    game.storage.has_won = True
    assert picture(game) != locked
    click(game, "Vô tận")
    assert game.game_state == "TANK_SELECT" and game.endless
    key(game, pygame.K_ESCAPE)
    key(game, pygame.K_v)
    assert game.game_state == "TANK_SELECT" and game.endless


@pytest.mark.parametrize("name", list(DIFFICULTIES))
@pytest.mark.parametrize("map_id", list(MAPS))
def test_winning_anywhere_unlocks_it(screen, path, name, map_id):
    game = main.Game(screen, random.Random(1), Storage(path))
    game.set_difficulty(name)
    game.set_map(map_id)
    game.start()
    game.tutorial = None
    game.waves.start(len(WAVES))
    clear_wave(game)
    assert game.game_state == "VICTORY" and game.has_unlocked
    assert game.storage.has_won and Storage(path).has_won
    game.start() # Lần sau thắng nữa thì không báo lại
    assert not game.has_unlocked


def test_reaching_the_last_wave_is_not_winning(game):
    game.waves.start(len(WAVES))
    game.player.hp = 0
    game.update(Keys(), 16)
    assert game.game_state == "GAME_OVER" and not game.storage.has_won


def write(path, data):
    with open(path, "w", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False)


def test_highest_score_without_killing_the_boss():
    others = sum(count for wave in WAVES for kind, count in wave.items() if kind != "boss")
    assert SCORE_WITHOUT_BOSS == (others + BOSS_SUMMONS) * SCORE_PER_KILL == 510


@pytest.mark.parametrize("score, unlocked", [(0, False), (510, False), (520, True)])
@pytest.mark.parametrize("place", [DEFAULT_MAP, "desert"])
def test_old_save_is_unlocked_only_if_the_boss_must_have_died(path, score, unlocked, place):
    """Tới đợt 5 chưa chắc đã thắng, nhưng điểm cao hơn mọi địch thường cộng lại thì chắc chắn đã hạ boss."""
    records = {"Vừa": {"score": score, "wave": 5}}
    write(path, {"records": records} if place == DEFAULT_MAP else {"map_records": {place: {"records": records}}})
    assert Storage(path).has_won is unlocked


@pytest.mark.parametrize("value", ["co", 1, None, []])
def test_strange_value_stays_locked_and_keeps_the_rest(path, value):
    write(path, {"has_won": value, "records": {"Vừa": {"score": 90, "wave": 2}}})
    storage = Storage(path)
    assert storage.has_won is False and storage.records["Vừa"]["score"] == 90
