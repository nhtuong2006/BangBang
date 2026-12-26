"""Chia đợt, nghỉ giữa đợt, giới hạn số địch và hệ số sát thương theo độ khó."""
from collections import Counter

import pygame
import pytest

import main
from bullet import EnemyBullet
from conftest import Keys, finish_countdown
from enemy import EnemyTank
from game_clock import game_clock
from item import Item
from settings import *
from waves import Waves

ESC = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE)


@pytest.fixture
def match(game):
    game.player.max_hp = game.player.hp = 10 ** 6
    return game


def run(game, ms):
    for _ in range(int(ms // 20)):
        game.update(Keys(), 20)


def clear_wave(game):
    """Hạ hết địch của đợt hiện tại ngay lập tức."""
    game.waves.queue.clear()
    game.enemies.clear()
    game.update(Keys(), 20)


def go_to_wave(game, number):
    while game.waves.number < number:
        clear_wave(game)
    game.waves.break_until = game.next_spawn_time = game_clock.get_ticks()


# --- Thành phần các đợt ---

def test_wave_sizes_and_types():
    assert [sum(wave.values()) for wave in WAVES] == [6, 8, 10, 12, 14]
    assert WAVES[-1]["boss"] == 1 # 13 địch rồi tới boss
    assert [set(wave) for wave in WAVES] == [{"tank"}, {"tank", "kamikaze"}] + [{"tank", "kamikaze", "sniper"}] * 2 + [
        {"tank", "kamikaze", "sniper", "boss"}]


@pytest.mark.parametrize("number", range(1, 6))
def test_each_wave_spawns_exactly_what_is_declared(match, number):
    go_to_wave(match, number)
    seen = Counter()
    for _ in range(60):
        run(match, ENEMY_SPAWN_INTERVAL / 4)
        if match.waves.number != number or match.game_state != "PLAYING":
            break
        seen.update(enemy.KIND for enemy in match.enemies)
        match.enemies.clear()
    assert seen == Counter(WAVES[number - 1])


@pytest.mark.parametrize("name", list(DIFFICULTIES))
def test_number_of_enemies_at_once_follows_difficulty(match, name):
    match.difficulty = name
    go_to_wave(match, 4)
    most = snipers = 0
    for _ in range(150):
        run(match, 200)
        for enemy in match.enemies:  # không cho Kamikaze tự nổ làm giảm số địch
            enemy.x, enemy.y = 1700, 900
        most = max(most, len(match.enemies))
        snipers = max(snipers, sum(enemy.KIND == "sniper" for enemy in match.enemies))
    assert most == DIFFICULTIES[name]["max_enemies"]
    assert snipers <= MAX_SNIPERS


def test_third_sniper_waits_but_others_do_not():
    waves = Waves(main.random.Random(1))
    waves.queue = ["sniper", "tank", "sniper"]
    two = [type("E", (), {"KIND": "sniper"})] * MAX_SNIPERS
    assert waves.take_next(two, 9) == "tank"
    assert waves.take_next(two, 9) is None
    assert waves.queue == ["sniper", "sniper"]
    assert waves.take_next(two[:1], 9) == "sniper"


# --- Chuyển đợt ---

def test_remaining_counts_kills_not_tanks_on_the_map(match):
    from bullet import Bullet
    total = match.waves.get_remaining()
    match.spawn_enemy()
    enemy = match.enemies[0]
    assert match.waves.get_remaining() == total
    enemy.hp = 1
    match.player_bullets = [Bullet(enemy.x, enemy.y, 0)]
    match.update(Keys(), 20)
    assert match.waves.get_remaining() == total - 1

def test_wave_is_not_over_while_enemies_remain(match):
    match.waves.queue.clear()
    match.enemies = [EnemyTank(300, 1000)]
    match.update(Keys(), 20)
    assert match.waves.number == 1
    match.enemies.clear()
    match.enemies, match.waves.queue = [], ["tank"]
    match.next_spawn_time = float("inf")
    match.update(Keys(), 20)
    assert match.waves.number == 1


def test_break_heals_refills_and_clears_enemy_bullets(game):
    game.player.hp, game.player.mp = 40, 5
    far = EnemyBullet(300, 300, 0)
    game.enemy_bullets = [far]
    game.items = [Item(300, 300, "HP")]
    clear_wave(game)
    assert game.waves.number == 2 and game.waves.is_break(game_clock.get_ticks())
    assert game.player.hp == 40 + WAVE_HEAL and game.player.mp == game.player.max_mp
    assert game.enemy_bullets == [] and len(game.items) == 1


def test_heal_text_does_not_cover_the_break_banner(game):
    import hud
    game.player.hp = 40
    clear_wave(game)
    text = next(popup for popup in game.fx.popups if "máu" in popup.text)
    screen_y = text.y - game.get_camera()[1]
    assert screen_y - 46 - text.size > hud.BANNER_Y + 62 + 20 # Bay lên cao nhất 46px vẫn ở dưới dòng đếm ngược


def test_break_never_overheals(game):
    game.player.hp = PLAYER_MAX_HP - 5
    clear_wave(game)
    assert game.player.hp == PLAYER_MAX_HP


def test_no_enemy_during_break_then_fight_starts(match):
    clear_wave(match)
    run(match, WAVE_BREAK - 100)
    assert match.enemies == [] and match.waves.is_break(game_clock.get_ticks())
    run(match, 200)
    assert len(match.enemies) == 1 and not match.waves.is_break(game_clock.get_ticks())


def test_pausing_during_the_break_stops_the_countdown(match):
    clear_wave(match)
    run(match, 1000)
    before = match.waves.get_countdown(game_clock.get_ticks())
    match.handle_event(ESC)
    run(match, 60000)
    assert match.waves.get_countdown(game_clock.get_ticks()) == before == 4
    match.handle_event(ESC)
    finish_countdown(match)
    run(match, WAVE_BREAK - 1100)
    assert match.enemies == []
    run(match, 200)
    assert len(match.enemies) == 1


def test_countdown_goes_from_five_to_one(match):
    clear_wave(match)
    seen = []
    while match.waves.is_break(game_clock.get_ticks()):
        seen.append(match.waves.get_countdown(game_clock.get_ticks()))
        match.update(Keys(), 20)
    assert sorted(set(seen), reverse=True) == [5, 4, 3, 2, 1]


def test_new_match_starts_from_wave_one(match):
    go_to_wave(match, 3)
    match.start()
    assert match.waves.number == 1 and match.waves.get_remaining() == sum(WAVES[0].values())


def test_dying_while_clearing_a_wave_is_game_over(game):
    from enemy import KamikazeEnemy
    game.waves.queue.clear()
    game.player.hp = 1
    game.enemies = [KamikazeEnemy(game.player.x + 50, game.player.y)]
    game.update(Keys(), 16)
    assert game.game_state == "GAME_OVER" and game.waves.number == 1 and game.player.hp == 0


# --- Hệ số sát thương ---

@pytest.mark.parametrize("name, expected", [("Dễ", 6), ("Vừa", 10), ("Khó", 12)])
def test_damage_depends_on_difficulty(game, name, expected):
    game.difficulty = name
    game.damage_player(10)
    assert game.player.hp == PLAYER_MAX_HP - expected
    assert game.fx.popups[-1].text == f"-{expected}"


def test_levels_get_harder():
    levels = list(DIFFICULTIES.values())
    assert [level["damage"] for level in levels] == [0.6, 1.0, 1.2]
    assert [level["max_enemies"] for level in levels] == [5, 6, 8]


# --- Hiển thị ---

def picture(game):
    game.draw()
    return pygame.image.tobytes(game.screen, "RGB")


def test_break_banner_shows_only_during_break(match, monkeypatch):
    shown = []
    monkeypatch.setattr(match.hud, "draw_banner", lambda *args: shown.append(1))
    clear_wave(match)
    match.draw()
    assert shown
    shown.clear()
    match.waves.break_until = game_clock.get_ticks()
    match.draw()
    assert not shown


def test_result_shows_reached_wave(match):
    match.game_state, match.end_time = "GAME_OVER", END_SCREEN_DELAY
    first = picture(match)
    match.waves.number = 4
    assert picture(match) != first
