"""Thân thiện với người mới: nhãn tank, chọn sẵn lần đầu, gợi ý trong trận, mách nước khi thua."""
import json

import pygame
import pytest

import guide
import tutorial
from bush import Bush
from command import Command
from conftest import Keys, finish_countdown
from enemy import EnemyTank
from main import Game
from settings import *
from storage import Storage
from tanks import TANK_TYPES
from test_menu import click


@pytest.fixture
def path(tmp_path):
    return str(tmp_path / "save.json")


@pytest.fixture
def newcomer(screen, path):
    """Người vừa cài game, chưa có file lưu."""
    game = Game(screen, storage=Storage(path))
    game.game_state = "TANK_SELECT"
    return game


def key(game, code):
    game.handle_event(pygame.event.Event(pygame.KEYDOWN, key=code))


def run(game, command=Command(), steps=1):
    for _ in range(steps):
        game.update(command, STEP)


# --- Thẻ tank ---
def test_every_tank_has_a_level():
    assert {name: kind.level for name, kind in TANK_TYPES.items()} == {
        "heavy": "Dễ chơi", "balanced": "Trung bình", "marksman": "Trung bình", "scout": "Khó"}
    assert all(kind.level in TANK_LEVELS for kind in TANK_TYPES.values())
    assert "Dễ" not in TANK_TYPES["balanced"].description


# --- Chọn sẵn và nhớ độ khó ---
def test_first_run_picks_the_easy_way(newcomer):
    assert (newcomer.tank, newcomer.difficulty) == ("heavy", "Dễ")


def test_changing_only_the_volume_keeps_the_first_run_choices(newcomer, path, screen):
    newcomer.toggle_mute()
    again = Game(screen, storage=Storage(path))
    assert (again.tank, again.difficulty, again.storage.tutorial_done) == ("heavy", "Dễ", False)


def test_difficulty_is_remembered(newcomer, path, screen):
    newcomer.set_difficulty("Khó")
    assert Game(screen, storage=Storage(path)).difficulty == "Khó"


@pytest.mark.parametrize("difficulty", ["Siêu khó", 3, None, ["Dễ"]])
def test_strange_difficulty_in_the_file(path, difficulty):
    with open(path, "w", encoding="utf-8") as file:
        json.dump({"difficulty": difficulty}, file)
    assert Storage(path).difficulty == DEFAULT_DIFFICULTY


def test_old_players_are_not_treated_as_new(path, screen):
    with open(path, "w", encoding="utf-8") as file:
        json.dump({"music": 0.2, "records": {"Vừa": {"score": 340, "wave": 4}}}, file)
    game = Game(screen, storage=Storage(path))
    assert (game.tank, game.difficulty) == (DEFAULT_TANK, DEFAULT_DIFFICULTY)
    game.start()
    assert game.tutorial is None


# --- Gợi ý trong trận ---
def test_enemies_wait_until_every_step_is_done(newcomer):
    game = newcomer
    key(game, pygame.K_RETURN)
    assert game.game_state == "PLAYING" and game.tutorial.waiting == ["move", "shoot", "skill", "bush"]
    run(game, steps=600)
    assert game.enemies == [] and game.waves.is_break(10 ** 9) is False
    run(game, Keys(pygame.K_d), 120)
    assert game.tutorial.waiting == ["shoot", "skill", "bush"]
    run(game, Command(aim=0, fire=True))
    assert game.tutorial.waiting == ["skill", "bush"]
    run(game, Command(skills=frozenset({"armor"})))
    assert game.tutorial.waiting == ["bush"] and game.enemies == []
    game.player.x, game.player.y = game.bushes[0].rect.center
    run(game)
    assert game.tutorial is None and game.storage.tutorial_done
    assert game.player.mp == game.player.max_mp
    run(game, steps=round(ENEMY_SPAWN_INTERVAL / STEP) - 5)
    assert game.enemies == []
    run(game, steps=10)
    assert len(game.enemies) == 1


def test_steps_can_be_done_in_any_order(newcomer):
    newcomer.start()
    newcomer.player.x, newcomer.player.y = newcomer.bushes[0].rect.center
    run(newcomer)
    assert "bush" not in newcomer.tutorial.waiting


def test_a_tiny_move_or_an_empty_click_is_not_enough(newcomer):
    newcomer.start()
    run(newcomer, Keys(pygame.K_d), 10)
    newcomer.player.last_shot = 0
    run(newcomer, Command(skills=frozenset({"homing"}))) # Kỹ năng mà tank này không có
    assert newcomer.tutorial.waiting == ["move", "shoot", "skill", "bush"]


def test_enter_skips_it_and_it_never_comes_back(newcomer, path, screen):
    newcomer.start()
    key(newcomer, pygame.K_RETURN)
    assert newcomer.tutorial is None and newcomer.game_state == "PLAYING"
    newcomer.start()
    assert newcomer.tutorial is None
    again = Game(screen, storage=Storage(path))
    again.start()
    assert again.tutorial is None


def test_leaving_halfway_shows_it_again(newcomer, path, screen):
    newcomer.start()
    newcomer.go_to_menu()
    again = Game(screen, storage=Storage(path))
    again.start()
    assert again.tutorial


def test_pausing_does_not_finish_it(newcomer):
    newcomer.start()
    key(newcomer, pygame.K_ESCAPE)
    key(newcomer, pygame.K_ESCAPE)
    key(newcomer, pygame.K_RETURN) # Đang đếm ngược thì chưa bỏ qua
    finish_countdown(newcomer)
    assert newcomer.tutorial


def test_finished_step_disappears(newcomer):
    game = newcomer
    game.start()
    names = lambda: [name for name, _, _ in game.tutorial.get_panels()]
    run(game, Command(aim=0, fire=True))
    assert "tutorial shoot" in names() # Còn hiện viền xanh một lát
    run(game, steps=round(tutorial.DONE_TIME / STEP) + 1)
    assert names() == ["tutorial move", "tutorial skill", "tutorial bush", "tutorial skip"]


@pytest.mark.parametrize("open_it", ["key", "button"])
def test_practice_again_from_the_guide(game, open_it):
    game.game_state = "START_MENU"
    game.bushes = [Bush(1500, 900, 200, 200)]
    game.start()
    assert game.tutorial is None
    game.game_state = "START_MENU"
    key(game, pygame.K_h)
    key(game, pygame.K_t) if open_it == "key" else click(game, "Tập lái")
    assert game.game_state == "PLAYING" and game.tutorial and not game.menu.overlay


def test_practice_during_a_match_asks_first(game):
    game.game_state, game.score = "PAUSED", 70
    key(game, pygame.K_h)
    click(game, "Tập lái")
    key(game, pygame.K_ESCAPE)
    assert game.game_state == "PAUSED" and game.score == 70 and not game.menu.overlay
    key(game, pygame.K_h)
    key(game, pygame.K_t)
    click(game, "Có")
    assert game.game_state == "PLAYING" and game.tutorial and game.score == 0
    assert game.storage.records[DEFAULT_DIFFICULTY]["score"] == 70


def test_hints_use_the_words_of_the_guide(screen):
    rows = [row for _, rows, _ in tutorial.STEPS.values() for row in rows]
    assert rows == guide.CONTROLS[:4]


def test_hints_fit_on_screen_and_do_not_cover_the_tank_or_other_panels(newcomer):
    game = newcomer
    game.start()
    run(game)
    panels = game.hud.get_panels(game)
    rects = [rect for _, rect, _ in panels]
    player = game.player.get_rect().move(*(-round(c) for c in game.get_camera()))
    for i, rect in enumerate(rects):
        assert game.screen.get_rect().contains(rect) and rect.collidelist(rects[i + 1:]) == -1
        assert not rect.colliderect(player)
    for name, (_, rows, _) in tutorial.STEPS.items():
        image = tutorial.get_step_image(name, False)
        bare = pygame.Rect(0, 0, 8, image.get_height() - 24).move(image.get_width() - 12, 12)
        assert len({tuple(image.get_at((x, y))) for x in range(bare.left, bare.right - 4) for y in range(bare.top, bare.bottom)}) == 1 # Chữ không tràn mép phải
    game.draw()


# --- Khi thua ---
@pytest.mark.parametrize("kind", ["tank", "sniper", "kamikaze", "boss"])
def test_defeat_names_the_killer_and_the_answer(game, kind):
    game.damage_player(5, source="tank")
    assert game.killer is None
    game.damage_player(10 ** 4, source=kind)
    game.update(Keys(), STEP)
    assert game.game_state == "GAME_OVER" and game.killer == kind
    game.end_time = END_SCREEN_DELAY
    game.draw()
    advised = pygame.image.tobytes(game.screen, "RGB")
    game.killer = None
    game.draw()
    assert pygame.image.tobytes(game.screen, "RGB") != advised
    game.start()
    assert game.killer is None


def test_killer_of_a_real_shot(game):
    enemy = EnemyTank(game.player.x + 200, game.player.y)
    game.player.hp = 1
    enemy.controller = None
    game.enemies = [enemy]
    for _ in range(600):
        run(game)
        if game.game_state == "GAME_OVER":
            break
    assert game.killer == "tank"


def test_advice_matches_the_guide():
    for kind in ("tank", "sniper", "kamikaze", "boss"):
        assert guide.get_enemy(kind)[0].KIND == kind
