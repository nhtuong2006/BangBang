"""Game báo đúng tiếng, địch tàng hình không lộ vị trí, cảnh báo luôn có kênh, máy không loa vẫn chạy."""
import math
import os
import shutil
import subprocess
import sys

import pygame
import pytest

import audio
from audio import ALERT, CENTER, CHANNELS, EFFECT, KINDS, TRACKS, Audio, locate
from bullet import Bullet, EnemyBullet
from command import DASH, HOMING, SHIELD, SPREAD, Command
from conftest import Keys
from enemy import BossEnemy, EnemyTank, KamikazeEnemy, SniperEnemy
from game_clock import game_clock
from item import Item
from settings import *
from storage import Storage

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


@pytest.fixture
def heard(game, monkeypatch):
    """Danh sách (tên, độ to hai tai) của mọi tiếng Game yêu cầu phát."""
    game.next_spawn_time = float("inf")
    game.waves.break_until = 0
    calls = []
    monkeypatch.setattr(game.audio, "play", lambda name, ears=CENTER: calls.append((name, ears)))
    game.update(Keys(), 16)
    calls.clear()
    return calls


def names(heard):
    return [name for name, _ in heard]


def step(game, command=None, count=1):
    for _ in range(count):
        game.update(command or Keys(), 16)


def hide(tank):
    """Đang nấp trong bụi. Game tính lại is_hidden mỗi khung hình nên phải ghi đè cả hàm."""
    tank.is_concealed = lambda: True
    return tank


def frozen(enemy):
    enemy.controller = type("Idle", (), {"state": "PATROL", "think": lambda self, world: Command(), "on_hit": lambda self, *a: None})()
    return enemy


# --- Sự kiện gọi đúng tiếng ---

@pytest.mark.parametrize("command, expected", [
    (Command(aim=0, fire=True), {"shot_player"}),
    (Command(aim=0, skills=frozenset({SPREAD})), {"shot_spread"}),
    (Command(aim=0, skills=frozenset({HOMING})), {"shot_homing"}),
    (Command(aim=0, fire=True, skills=frozenset({HOMING})), {"shot_player", "shot_homing"}),
    (Command(skills=frozenset({DASH})), {"dash"}),
    (Command(skills=frozenset({SHIELD})), {"shield_on"}),
])
def test_player_actions(game, heard, command, expected):
    step(game, command)
    assert set(names(heard)) == expected


def test_holding_dash_sounds_once(game, heard):
    step(game, Command(skills=frozenset({DASH})), 10)
    assert names(heard).count("dash") == 1


def test_not_enough_energy_sounds_once_while_holding(game, heard):
    game.player.mp = 0
    step(game, Command(skills=frozenset({SHIELD})), 30)
    assert names(heard) == ["no_energy"]


@pytest.mark.parametrize("enemy_type, sound", [(EnemyTank, "shot_tank"), (SniperEnemy, "shot_sniper"), (BossEnemy, "shot_boss")])
def test_enemy_shots(game, heard, enemy_type, sound):
    game.player.max_hp = game.player.hp = 10 ** 6
    enemy = enemy_type(game.player.x + 280, game.player.y)
    enemy.last_shot_time = -10 ** 6
    game.enemies = [enemy]
    step(game, count=400)
    assert sound in names(heard)


def test_hits(game, heard):
    player = game.player
    game.enemies = [frozen(EnemyTank(player.x + 300, player.y))]
    game.player_bullets = [Bullet(player.x + 290, player.y, 0)]
    step(game)
    assert names(heard) == ["hit_enemy"]
    heard.clear()
    game.enemy_bullets = [EnemyBullet(player.x + 40, player.y, math.pi)]
    step(game)
    assert names(heard) == ["hurt"]
    heard.clear()
    player.is_shielded, player.shield_start_time = True, game_clock.get_ticks()
    game.enemy_bullets = [EnemyBullet(player.x + 40, player.y, math.pi)]
    step(game)
    assert names(heard) == ["shield_block"]


def test_kill_explodes(game, heard):
    enemy = frozen(EnemyTank(game.player.x + 300, game.player.y))
    enemy.hp = 1
    game.enemies = [enemy, frozen(EnemyTank(300, 300))]
    game.player_bullets = [Bullet(enemy.x, enemy.y, 0)]
    step(game)
    assert "explosion" in names(heard)


@pytest.mark.parametrize("kind, sound", [("HP", "pickup_hp"), ("MP", "pickup_mp"), ("STAR", "pickup_star")])
def test_pickups(game, heard, kind, sound):
    game.items = [Item(game.player.x, game.player.y, kind)]
    step(game)
    assert names(heard) == [sound]


def test_countdown_and_next_wave(game, heard):
    game.waves.queue.clear()
    step(game)
    assert names(heard) == ["wave_clear"]
    heard.clear()
    game.next_spawn_time = float("inf")
    step(game, count=int(WAVE_BREAK / 16) + 5)
    assert names(heard) == ["count_tick"] * 3 + ["count_go"]


def test_heartbeat_only_when_almost_dead(game, heard):
    step(game, count=130)
    assert heard == []
    game.player.hp = 20
    step(game, count=130)
    assert names(heard) == ["heartbeat"] * 3


def test_boss_warnings(game, heard):
    game.player.max_hp = game.player.hp = 10 ** 6
    boss = BossEnemy(game.player.x + 280, game.player.y)
    game.enemies = [boss]
    step(game)
    assert names(heard) == ["boss_appear"]
    while boss.locked_angle is None:
        step(game)
    assert names(heard) == ["boss_appear", "boss_charge"]


def test_sniper_aim_sounds_once_per_lock(game, heard):
    game.player.max_hp = game.player.hp = 10 ** 6
    sniper = SniperEnemy(game.player.x + 300, game.player.y)
    game.enemies = [sniper]
    while not game.enemy_bullets:
        step(game)
    assert names(heard).count("sniper_aim") == 1


def beeps(game, heard, distance):
    enemy = frozen(KamikazeEnemy(game.player.x + distance, game.player.y))
    game.enemies = [enemy]
    heard.clear()
    game.audio.clear()
    step(game, count=125) # 2 giây
    return names(heard).count("kamikaze_beep")


def test_kamikaze_beeps_faster_when_closer(game, heard):
    assert beeps(game, heard, KAMIKAZE_BEEP_RANGE + 50) == 0
    assert 0 < beeps(game, heard, 440) < beeps(game, heard, 250) < beeps(game, heard, 110)


@pytest.mark.parametrize("state, sound", [("VICTORY", "victory"), ("GAME_OVER", "defeat")])
def test_end_of_match(game, heard, state, sound):
    game.game_state = state
    step(game, count=5)
    assert names(heard) == [sound]


# --- Vị trí ---

def test_sound_is_quieter_far_away_and_leans_to_its_side(game):
    player = game.player
    near, far = locate(player.x + 100, player.y, player), locate(player.x + 900, player.y, player)
    assert max(near) == 1 and 0 < max(far) < 0.4
    assert far[1] > far[0] > 0
    left, right = locate(player.x - 500, player.y, player), locate(player.x + 500, player.y, player)
    assert left == right[::-1] and left[0] > left[1]
    assert locate(player.x + HEARING_RANGE, player.y, player) == (0, 0)
    assert locate(player.x, player.y, player) == CENTER


# --- Địch đang nấp không bị lộ ---

def test_hidden_kamikaze_makes_no_warning(game, heard):
    game.enemies = [hide(frozen(KamikazeEnemy(game.player.x + 150, game.player.y)))]
    step(game, count=100)
    assert heard == []


def test_hidden_kamikaze_does_not_replace_a_visible_one(game, heard):
    game.enemies = [hide(frozen(KamikazeEnemy(game.player.x - 120, game.player.y))), frozen(KamikazeEnemy(game.player.x + 400, game.player.y))]
    step(game, count=60)
    assert heard and all(ears[1] > ears[0] for _, ears in heard)


def test_hitting_a_hidden_enemy_is_silent(game, heard):
    enemy = hide(frozen(EnemyTank(game.player.x + 300, game.player.y)))
    game.enemies = [enemy]
    game.player_bullets = [Bullet(enemy.x, enemy.y, 0)]
    step(game)
    assert enemy.hp < enemy.max_hp and heard == []


def test_hidden_sniper_aim_is_heard_without_direction(game, heard):
    for x in (-300, 200, 420):
        sniper = hide(frozen(SniperEnemy(game.player.x + x, game.player.y + 60)))
        sniper.locked_angle = 0.0
        sniper.fire = lambda command, walls: []
        game.enemies = [sniper]
        step(game)
    assert heard == [("sniper_aim", CENTER)] * 3


# --- Kênh phát (dùng loa giả của SDL) ---

@pytest.fixture
def speaker(screen):
    sound = Audio(Storage())
    assert sound.open()
    yield sound
    pygame.mixer.stop()


def busy(group):
    return [c for c in CHANNELS[group] if pygame.mixer.Channel(c).get_busy()]


def test_every_sound_is_loaded(speaker):
    assert set(speaker.sounds) == set(KINDS) | set(TRACKS)


def test_limit_per_kind(speaker):
    for _ in range(12):
        speaker.time += 100
        speaker.play("explosion")
    assert len(busy(EFFECT)) == KINDS["explosion"].limit


def test_same_instant_hits_do_not_pile_up(speaker):
    for _ in range(12):
        speaker.play("hit_wall")
    assert len(busy(EFFECT)) == 1


def test_warning_always_gets_a_channel(speaker):
    for _ in range(30):
        speaker.time += 100
        for name, kind in KINDS.items():
            if kind.group == EFFECT:
                speaker.play(name)
    speaker.play("sniper_aim")
    speaker.play("boss_charge")
    assert len(busy(ALERT)) == 2


def test_far_sound_does_not_cut_a_near_one(speaker):
    for _ in range(KINDS["explosion"].limit):
        speaker.time += 100
        speaker.play("explosion")
    before = dict(speaker.playing)
    speaker.time += 100
    speaker.play("explosion", (0.2, 0.1))
    assert speaker.playing == before


def test_pause_stops_match_sounds_and_lowers_music(speaker, game):
    game.audio = speaker
    step(game, count=100)
    loud = max(map(speaker.get_music_level, speaker.decks))
    speaker.play("boss_explosion")
    game.game_state = "PAUSED"
    step(game, count=60)
    pygame.time.wait(150)
    assert max(map(speaker.get_music_level, speaker.decks)) == pytest.approx(loud * PAUSED_MUSIC_VOLUME, rel=0.05)
    assert len(busy(EFFECT)) == 1 # Đang dừng chứ không mất
    game.go_to_menu()
    step(game)
    assert busy(EFFECT) == []


def test_music_follows_the_situation_and_crossfades(speaker, game):
    game.audio = speaker
    active = lambda: {deck[0] for deck in speaker.decks.values() if deck[0]}
    game.next_spawn_time = float("inf")
    game.game_state = "START_MENU"
    step(game, count=100)
    assert active() == {"music_menu"}
    game.game_state = "PLAYING"
    step(game, count=20)
    assert active() == {"music_menu", "music_battle"}
    step(game, count=100)
    assert active() == {"music_battle"}
    game.enemies = [frozen(BossEnemy(300, 300))]
    step(game, count=100)
    assert active() == {"music_boss"}
    game.game_state = "GAME_OVER"
    step(game, count=100)
    assert active() == set()


def test_mute_silences_everything_and_m_key_works(speaker, game):
    game.audio = speaker
    speaker.storage = game.storage
    step(game, count=100)
    speaker.play("explosion")
    press_m = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_m)
    for state in ("PLAYING", "PAUSED", "START_MENU", "GAME_OVER"):
        game.game_state = state
        game.handle_event(press_m)
        assert game.storage.muted and busy(EFFECT) == []
        assert max(map(speaker.get_music_level, speaker.decks)) == 0
        speaker.play("explosion")
        assert busy(EFFECT) == []
        game.handle_event(press_m)
        assert not game.storage.muted


# --- Thiếu loa, thiếu file ---

def test_missing_and_broken_files_only_silence_those_sounds(screen, tmp_path):
    shutil.copy(os.path.join(ROOT, "sounds", "dash_1.wav"), tmp_path)
    (tmp_path / "hurt_1.wav").write_bytes(b"khong phai wav")
    sound = Audio(Storage(), str(tmp_path))
    assert sound.open() and set(sound.sounds) == {"dash"}
    for name in KINDS:
        sound.play(name)


def test_game_runs_without_a_speaker():
    code = ("import pygame, main; from storage import Storage; from command import Command\n"
            "pygame.init(); g = main.Game(pygame.display.set_mode((1024, 768)), storage=Storage())\n"
            "assert g.audio.open() is False\n"
            "g.start()\n"
            "for i in range(300): g.update(Command(aim=0, fire=True), 16)\n"
            "g.audio.toggle_mute(); g.audio.toggle_mute(); g.go_to_menu(); g.update(Command(), 16); g.draw(); print('chay tot')")
    env = {**os.environ, "SDL_AUDIODRIVER": "khong_co", "SDL_VIDEODRIVER": "dummy", "PYTHONIOENCODING": "utf-8"}
    result = subprocess.run([sys.executable, "-c", code], cwd=ROOT, env=env, capture_output=True, text=True, encoding="utf-8")
    assert "chay tot" in result.stdout, result.stderr


def test_audio_never_changes_the_match(screen):
    """Có loa hay không thì cùng seed vẫn ra cùng một ván."""
    import random
    from main import Game
    results = []
    for with_sound in (False, True):
        random.seed(3)
        game = Game(screen, random.Random(3))
        if with_sound:
            assert game.audio.open()
        game.start()
        step(game, Command(1, 0, aim=0, fire=True), 900)
        results.append((game.player.x, game.player.hp, game.score, [(e.x, e.y, e.hp) for e in game.enemies]))
    pygame.mixer.stop()
    assert results[0] == results[1]
