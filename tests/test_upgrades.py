"""Nâng cấp sau mỗi đợt vô tận: chia thẻ, chọn thẻ, tác dụng, giới hạn cộng dồn và các trần."""
import math
import random
from collections import Counter

import pygame
import pytest

from bullet import Bullet
from command import Command
from conftest import Keys, finish_countdown
from enemy import BossEnemy, EnemyTank, KamikazeEnemy
from game_clock import game_clock
from settings import *
from tank import Tank
from tanks import TANK_TYPES
from test_endless import endless, key, picture
from test_menu import find, mouse, press, release
from test_waves import clear_wave, run
from upgrades import REPAIR, UPGRADE_TYPES, deal_cards

ALL = list(UPGRADE_TYPES)
TANK_IDS = list(TANK_TYPES)
STEP_MS = 1000 / FPS


def add(tank, name, times=None):
    for _ in range(UPGRADE_TYPES[name].limit if times is None else times):
        tank.add_upgrade(name)
    return tank


def full(tank):
    """Mọi nâng cấp đều tối đa."""
    for name in ALL:
        add(tank, name)
    return tank


def open_cards(game):
    clear_wave(game)
    assert game.game_state == "UPGRADE"
    game.update(Keys(), END_SCREEN_DELAY)


# --- Khai báo và chia thẻ ---
def test_twelve_upgrades_in_three_tiers():
    assert len(ALL) == 12 and {kind.tier for kind in UPGRADE_TYPES.values()} == set(UPGRADE_TIERS) and len(UPGRADE_TIERS) == 3
    assert len({tier["color"] for tier in UPGRADE_TIERS.values()}) == 3
    for kind in UPGRADE_TYPES.values():
        assert 2 <= kind.limit <= 5 and "{" not in kind.text


def test_three_different_cards():
    rng = random.Random(1)
    for _ in range(300):
        cards = deal_cards({}, rng)
        assert len({card.id for card in cards}) == len(cards) == 3 and REPAIR not in cards


def test_rare_cards_come_less_often():
    rng, seen = random.Random(2), Counter()
    for _ in range(2000):
        seen.update(card.tier for card in deal_cards({}, rng))
    common, rare, epic = (seen[tier] for tier in UPGRADE_TIERS)
    assert common > 1.5 * rare > 1.5 * 1.5 * epic > 0


def test_full_upgrades_never_appear_again():
    rng = random.Random(3)
    left = {"speed", "steal", "damage", "max_mp"}
    owned = {name: kind.limit for name, kind in UPGRADE_TYPES.items() if name not in left}
    for _ in range(100):
        assert {card.id for card in deal_cards(owned, rng)} < left


@pytest.mark.parametrize("left", [[], ["speed"], ["speed", "steal"]])
def test_repair_card_fills_in_when_upgrades_run_out(left):
    owned = {name: kind.limit for name, kind in UPGRADE_TYPES.items() if name not in left}
    cards = deal_cards(owned, random.Random(4))
    assert sorted(card.id for card in cards) == sorted(left + [REPAIR.id])


def test_whole_match_never_goes_past_a_limit(endless):
    """Chọn bừa 60 đợt liền: không cái nào vượt giới hạn, hết thì chỉ còn thẻ hồi máu."""
    rng = random.Random(5)
    for _ in range(60):
        open_cards(endless)
        endless.choose_upgrade(rng.randrange(len(endless.cards)))
        finish_countdown(endless)
    assert endless.player.upgrades == {name: kind.limit for name, kind in UPGRADE_TYPES.items()}
    open_cards(endless)
    assert endless.cards == [REPAIR]
    endless.player.max_hp, endless.player.hp = 200, 60
    endless.choose_upgrade(0)
    assert endless.player.hp == 60 + REPAIR.step and REPAIR.id not in endless.player.upgrades


# --- Màn chọn thẻ ---
def test_match_stands_still_while_choosing(endless):
    clear_wave(endless)
    before = game_clock.get_ticks(), endless.waves.number, endless.player.x
    for _ in range(3000): # Năm mươi giây
        endless.update(Keys(pygame.K_d, firing=True), STEP_MS)
    assert (game_clock.get_ticks(), endless.waves.number, endless.player.x) == before
    assert endless.game_state == "UPGRADE" and endless.player_bullets == [] and not endless.enemies


@pytest.mark.parametrize("i", range(3))
def test_choose_with_keys_then_count_down(endless, i):
    for first in (pygame.K_1, pygame.K_KP1):
        open_cards(endless)
        card, before = endless.cards[i], endless.player.upgrades.get(endless.cards[i].id, 0)
        key(endless, first + i)
        assert endless.player.upgrades[card.id] == before + 1 and endless.cards is None
        assert endless.get_countdown() == 3
        finish_countdown(endless)
    run(endless, ENDLESS_SPAWN_DELAY - 100)
    assert not endless.enemies
    run(endless, 200)
    assert endless.enemies


@pytest.mark.parametrize("i", range(3))
def test_choose_with_the_mouse(endless, i):
    open_cards(endless)
    card, spot = endless.cards[i], endless.menu.get_buttons()[i].rect.center
    press(endless, spot), release(endless, spot)
    assert endless.player.upgrades == {card.id: 1} and endless.game_state == "COUNTDOWN"


def test_cards_wait_so_frantic_shooting_does_not_pick_one(endless):
    clear_wave(endless)
    assert endless.menu.get_buttons() == []
    key(endless, pygame.K_1)
    press(endless, (WIDTH // 2, HEIGHT // 2))           # Đang giữ chuột bắn thì thẻ hiện ra
    endless.update(Keys(), END_SCREEN_DELAY)
    release(endless, (WIDTH // 2, HEIGHT // 2))
    assert endless.game_state == "UPGRADE" and endless.player.upgrades == {}
    key(endless, pygame.K_4)
    assert endless.game_state == "UPGRADE"


def test_pausing_keeps_the_same_cards(endless):
    open_cards(endless)
    cards = endless.cards
    key(endless, pygame.K_ESCAPE)
    assert endless.game_state == "PAUSED"
    key(endless, pygame.K_ESCAPE)
    assert endless.game_state == "UPGRADE" and endless.cards is cards


def test_normal_mode_has_no_cards(game):
    game.start()
    game.tutorial = None
    clear_wave(game)
    assert game.game_state == "PLAYING" and game.cards is None and game.waves.is_break(game_clock.get_ticks())


def test_cards_after_a_boss(endless):
    endless.waves.start(5)
    endless.waves.queue.clear()
    endless.spawn_enemy(BossEnemy)
    endless.damage_enemy(endless.get_boss(), 10 ** 6)
    run(endless, BOSS_DEATH_TIME + 60)
    assert endless.game_state == "UPGRADE" and endless.waves.number == 6


def test_cards_fit_and_look_different(endless):
    open_cards(endless)
    rects = [button.rect for button in endless.menu.get_buttons()]
    for i, rect in enumerate(rects):
        assert endless.screen.get_rect().contains(rect) and rect.collidelist(rects[i + 1:]) == -1
    pictures = set()
    for name in ALL:
        endless.cards = [UPGRADE_TYPES[name]]
        pictures.add(picture(endless))
        full_dots = dict(endless.player.upgrades)
        endless.player.upgrades[name] = 1               # Đã có một lần thì chấm sáng lên
        pictures.add(picture(endless))
        endless.player.upgrades = full_dots
    assert len(pictures) == 2 * len(ALL)


@pytest.mark.parametrize("state", ["PAUSED", "GAME_OVER"])
def test_chosen_upgrades_are_listed(endless, state):
    endless.game_state, endless.end_time = state, END_SCREEN_DELAY
    empty = picture(endless)
    add(endless.player, "steal", 1)
    one = picture(endless)
    add(endless.player, "steal", 1)
    assert len({empty, one, picture(endless)}) == 3
    full(endless.player)
    picture(endless)                                    # Đủ 12 thứ vẫn vẽ được


@pytest.mark.parametrize("again", ["start", "restart", "die"])
def test_playing_again_starts_clean(endless, again):
    full(endless.player)
    open_cards(endless)
    if again == "die":
        endless.go_to_menu()
        endless.choose_tank(endless=True)
    (endless.start if again != "restart" else endless.restart)()
    fresh = Tank(*endless.map.start, endless.tank)
    assert endless.cards is None and endless.player.upgrades == {} and endless.game_state == "PLAYING"
    same = [name for name in vars(fresh) if isinstance(getattr(fresh, name), (int, float))]
    assert {name: getattr(endless.player, name) for name in same} == {name: getattr(fresh, name) for name in same}


# --- Tác dụng, trên cả bốn tank ---
@pytest.mark.parametrize("kind", TANK_IDS)
def test_simple_numbers(game, kind):
    step = {name: UPGRADE_TYPES[name].step for name in ALL}
    plain, tank = Tank(500, 500, kind), Tank(500, 500, kind)
    tank.hp, tank.mp = 30, 10
    for name in ("max_hp", "speed", "fire_rate", "max_mp", "regen"):
        add(tank, name, 2)
    more = 2 * step["max_hp"] * plain.max_hp
    assert (tank.max_hp, tank.hp) == (pytest.approx(plain.max_hp + more), pytest.approx(30 + more))
    assert (tank.max_mp, tank.mp) == (plain.max_mp + 2 * step["max_mp"], 10 + 2 * step["max_mp"])
    assert tank.speed == pytest.approx(plain.speed * (1 + 2 * step["speed"]))
    assert tank.normal_shoot_cooldown == pytest.approx(plain.normal_shoot_cooldown / (1 + 2 * step["fire_rate"]))
    tank.update(Command(), [], [])
    assert tank.mp == pytest.approx(10 + 2 * step["max_mp"] + PLAYER_MP_REGEN * (1 + 2 * step["regen"]))


def test_speed_card_during_a_dash_does_not_break_the_dash(game):
    player = game.player
    player.start_dash()
    add(player, "speed", 1)
    assert player.speed == pytest.approx(player.base_speed * DASH_SPEED_MULTIPLIER) and player.base_speed > player.kind.speed
    for _ in range(40):
        game.update(Keys(), STEP_MS)
    assert player.speed == player.base_speed


@pytest.mark.parametrize("kind", TANK_IDS)
def test_damage_counts_for_every_attack(game, kind):
    """Mọi sát thương của người chơi đi qua damage_enemy: đạn thường, đạn kỹ năng, mìn, húc."""
    game.player = add(Tank(500, 500, kind), "damage")
    factor = 1 + 5 * UPGRADE_TYPES["damage"].step
    enemy = EnemyTank(900, 500)
    enemy.hp = enemy.max_hp = 1000
    game.enemies = [enemy]
    game.damage_enemy(enemy, RAM_DAMAGE)
    game.blast(900, 500, MINE_RADIUS, MINE_DAMAGE)
    assert enemy.hp == 1000 - int(RAM_DAMAGE * factor + 0.5) - int(MINE_DAMAGE * factor + 0.5)


@pytest.mark.parametrize("kind", TANK_IDS)
def test_bullets_fly_faster(game, kind):
    skills = frozenset(skill.skill for skill in TANK_TYPES[kind].skills)
    def shots(tank):
        tank.mp = 10 ** 6
        return tank.fire(Command(fire=True, skills=skills), [])
    factor = 1 + 3 * UPGRADE_TYPES["bullet_speed"].step
    plain, fast = shots(Tank(500, 500, kind)), shots(add(Tank(500, 500, kind), "bullet_speed"))
    assert len(plain) == len(fast) > 0
    for a, b in zip(plain, fast):
        assert math.hypot(b.dx, b.dy) == pytest.approx(factor * math.hypot(a.dx, a.dy)) and b.speed == pytest.approx(factor * a.speed)


@pytest.mark.parametrize("kind", TANK_IDS)
def test_extra_bullets(game, kind):
    for count in (1, 2):
        tank = add(Tank(500, 500, kind), "extra", count)
        shots = tank.fire(Command(fire=True), [])
        assert [bullet.damage for bullet in shots] == [tank.kind.damage] + [tank.kind.damage * EXTRA_BULLET_SHARE] * count
        assert len({round(math.atan2(b.dy, b.dx), 4) for b in shots}) == count + 1


def test_spread_gets_extra_bullets_too(game):
    tank = add(Tank(500, 500), "extra")
    shots = tank.fire(Command(skills=frozenset({"spread"})), [])
    assert len(shots) == 5 and len({round(math.atan2(b.dy, b.dx), 4) for b in shots}) == 5


def test_extra_bullets_keep_the_sound_of_the_gun(game, monkeypatch):
    played = []
    monkeypatch.setattr(game.audio, "play", lambda name, *args: played.append(name))
    tank = add(Tank(500, 500), "extra")
    game.audio.player_shot(tank.fire(Command(fire=True), []), "shot_player")
    game.audio.player_shot(tank.fire(Command(skills=frozenset({"spread"})), []), "shot_player")
    assert played == ["shot_player", "shot_spread"]


def test_steal_heals_on_kills_only(endless):
    player = endless.player
    add(player, "steal")
    player.max_hp, player.hp = 100, 50
    endless.enemies = [EnemyTank(300, 300)]
    endless.damage_enemy(endless.enemies[0], 1)
    assert player.hp == 50
    endless.damage_enemy(endless.enemies[0], 1000)
    gain = 2 * UPGRADE_TYPES["steal"].step
    assert player.hp == 50 + gain
    player.hp = 99
    endless.enemies = [EnemyTank(300, 300)]
    endless.damage_enemy(endless.enemies[0], 1000)
    assert player.hp == 100


def test_kamikaze_blowing_itself_up_heals_nothing(endless):
    player = add(endless.player, "steal")
    player.max_hp, player.hp = 100, 50
    endless.enemies = [KamikazeEnemy(player.x + 60, player.y)]
    endless.update(Keys(), 16)
    assert not endless.enemies and player.hp == 50 - KAMIKAZE_DAMAGE


def test_heal_after_each_wave(endless):
    player = add(endless.player, "heal", 2)
    player.max_hp, player.hp = 1000, 50
    clear_wave(endless)
    assert player.hp == 50 + ENDLESS_WAVE_HEAL * player.kind.hp + 2 * UPGRADE_TYPES["heal"].step


def test_heal_text_is_a_whole_number(game):
    """Thiết Giáp đang sửa xe thì máu lẻ, chữ bay lên không được hiện cả phần thập phân."""
    game.player.hp = game.player.max_hp - 12.666667
    clear_wave(game)
    assert any(popup.text == "+13 máu" for popup in game.fx.popups) and game.player.hp == game.player.max_hp


# --- Các trần ---
def test_damage_taken_has_a_floor(endless):
    player = full(endless.player)
    share = 1 - UPGRADE_TYPES["toughness"].limit * UPGRADE_TYPES["toughness"].step
    assert player.get_damage_factor() == pytest.approx(share) and share >= 0.7
    player.active_until["armor"] = game_clock.get_ticks() + 1000
    assert player.get_damage_factor() == pytest.approx(share * ARMOR_DAMAGE_FACTOR) and player.get_damage_factor() > 0.25


@pytest.mark.parametrize("kind", TANK_IDS)
def test_cooldown_has_a_floor(game, kind):
    tank = full(Tank(500, 500, kind))
    cut = UPGRADE_TYPES["cooldown"].limit * UPGRADE_TYPES["cooldown"].step
    assert cut <= 0.3
    durations = {"shield": SHIELD_DURATION, "armor": ARMOR_DURATION, "stealth": STEALTH_DURATION}
    for skill in tank.kind.skills:
        assert tank.get_cooldown(skill.skill) == pytest.approx(max(skill.cooldown * (1 - cut), durations.get(skill.skill, 0) / MAX_COVER))
        assert tank.get_cooldown(skill.skill) < skill.cooldown


@pytest.mark.parametrize("kind, skill, is_on", [("balanced", "shield", lambda tank: tank.is_shielded), ("heavy", "armor", lambda tank: tank.is_active("armor")),
                                                ("scout", "stealth", lambda tank: tank.is_active("stealth"))])
def test_protection_never_covers_more_than_half_the_time(game, kind, skill, is_on):
    """Giữ phím suốt hai phút với mọi nâng cấp và năng lượng vô hạn."""
    game.player = tank = full(Tank(500, 500, kind))
    game.next_spawn_time = float("inf")
    on = total = 0
    for _ in range(int(120000 / STEP_MS)):
        tank.mp = tank.max_mp
        game.update(Command(skills=frozenset({skill})), STEP_MS)
        on, total = on + is_on(tank), total + 1
    assert 0.45 < on / total <= 0.505


# --- Giả lập ---
def test_simulation_plays_endless_with_random_upgrades():
    import test_map_select # Thêm thư mục tools vào sys.path
    from simulate import ENDLESS_RANDOM, play_endless
    result = play_endless((3, "Khó", "balanced", "desert", ENDLESS_RANDOM))
    assert result.wave >= 2 and len(result.picks) == result.wave - 1 and set(result.picks) <= set(ALL) | {REPAIR.id}
    assert result == play_endless((3, "Khó", "balanced", "desert", ENDLESS_RANDOM))
