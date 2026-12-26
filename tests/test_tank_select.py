"""Màn chọn tank, nhớ tank lần trước và kỷ lục ghi kèm tank."""
import json

import pygame
import pytest

from conftest import Keys
from main import Game
from settings import *
from storage import Storage
from tank_cards import build_cards, get_tip
from tanks import TANK_TYPES, TankType
from test_menu import click, find, press, release

ALL = list(TANK_TYPES)


@pytest.fixture
def path(tmp_path):
    return str(tmp_path / "save.json")


@pytest.fixture
def select(game):
    game.game_state = "TANK_SELECT"
    return game


def key(game, code):
    game.handle_event(pygame.event.Event(pygame.KEYDOWN, key=code))


# --- Chọn ---
@pytest.mark.parametrize("tank", ALL)
def test_click_a_card_then_enter_the_match(select, tank):
    click(select, TANK_TYPES[tank].name)
    assert select.tank == tank and select.game_state == "TANK_SELECT"
    click(select, "Vào trận")
    assert select.game_state == "PLAYING" and select.player.kind.id == tank


@pytest.mark.parametrize("i, tank", enumerate(ALL))
def test_number_keys(select, i, tank):
    for first in (pygame.K_1, pygame.K_KP1):
        select.tank = ALL[i - 1]
        key(select, first + i)
        assert select.tank == tank and select.game_state == "TANK_SELECT"
    key(select, pygame.K_9) # Không có tank số 9
    assert select.tank == tank


def test_arrow_keys_wrap_around(select):
    seen = []
    for _ in ALL:
        key(select, pygame.K_RIGHT)
        seen.append(select.tank)
    assert seen == ALL[1:] + ALL[:1]
    key(select, pygame.K_LEFT)
    assert select.tank == ALL[-1]
    key(select, pygame.K_RETURN)
    assert select.game_state == "PLAYING" and select.player.kind.id == ALL[-1]


def test_number_keys_here_do_not_change_the_difficulty(select):
    key(select, pygame.K_3)
    assert select.difficulty == DEFAULT_DIFFICULTY


def test_going_back_does_not_record_anything(select):
    select.score = 500
    key(select, pygame.K_ESCAPE)
    assert select.game_state == "START_MENU"
    select.game_state = "TANK_SELECT"
    select.quit()
    assert select.storage.records[DEFAULT_DIFFICULTY]["score"] == 0


def test_double_click_on_start_does_not_enter_the_match(game):
    game.game_state = "START_MENU"
    spot = find(game, "Bắt đầu")
    for _ in range(2):
        press(game, spot), release(game, spot)
    assert game.game_state == "TANK_SELECT"


def test_nothing_happens_in_the_match_behind(select):
    before = select.rng.getstate()
    select.update(Keys(firing=True), 1000)
    assert select.player_bullets == [] and select.rng.getstate() == before


# --- Thẻ và giải thích ---
def test_every_skill_has_its_own_tip(select, monkeypatch):
    monkeypatch.setattr(pygame.mouse, "get_pos", lambda: (0, 0))
    select.draw()
    plain = pygame.image.tobytes(select.screen, "RGB")
    pictures = set()
    for card in select.menu.cards:
        for skill, rect in zip(card.kind.skills, card.skill_rects):
            assert card.rect.contains(rect) and select.menu.find_skill(rect.center) == (skill, rect)
            monkeypatch.setattr(pygame.mouse, "get_pos", lambda spot=rect.center: spot)
            select.draw()
            pictures.add(pygame.image.tobytes(select.screen, "RGB"))
            assert get_tip(skill).get_height() < 160
    assert plain not in pictures and len(pictures) == 16


def test_no_tips_on_other_screens(game):
    spot = game.menu.cards[0].skill_rects[0].center
    for state in ("START_MENU", "PLAYING", "PAUSED"):
        game.game_state = state
        assert game.menu.find_skill(spot) is None


@pytest.mark.parametrize("extra", [1, 2])
def test_more_tanks_still_fit(screen, monkeypatch, extra):
    """Thêm mục mới vào TANKS thì màn chọn tank tự có thêm thẻ."""
    for i in range(extra):
        monkeypatch.setitem(TANK_TYPES, f"new{i}", TankType(**{**TANK_TYPES["heavy"].__dict__, "id": f"new{i}", "name": "Tank Mới"}))
    cards = build_cards(None, lambda: "new0")
    assert len(cards) == 4 + extra
    for i, card in enumerate(cards):
        assert screen.get_rect().contains(card.rect) and card.rect.collidelist([c.rect for c in cards[i + 1:]]) == -1
        assert all(card.rect.contains(rect) for rect in card.skill_rects)
        card.draw(screen, False, False)


# --- Nhớ tank ---
def test_last_tank_is_remembered(screen, path):
    game = Game(screen, storage=Storage(path))
    assert game.tank == DEFAULT_TANK
    game.set_tank("scout")
    game.start()
    again = Game(screen, storage=Storage(path))
    assert again.tank == "scout"
    again.start()
    assert again.player.kind.id == "scout"


# --- Kỷ lục ---
def test_record_remembers_the_tank(path):
    storage = Storage(path)
    storage.add_result("Khó", 200, 3, "heavy")
    storage.add_result("Khó", 90, 4, "marksman")   # Ít điểm hơn nhưng xa hơn
    storage.add_result("Khó", 200, 4, "scout")     # Chỉ bằng thì không đổi chủ
    for s in (storage, Storage(path)):
        assert s.records["Khó"] == {"score": 200, "wave": 4}
        assert s.record_tanks["Khó"] == {"score": "heavy", "wave": "marksman"}
        assert s.record_tanks["Vừa"] == {"score": DEFAULT_TANK, "wave": DEFAULT_TANK}


def test_old_save_file_keeps_everything(path):
    old = {"music": 0.2, "effects": 0.4, "muted": True, "records": {"Dễ": {"score": 700, "wave": 5}, "Vừa": {"score": 340, "wave": 4}, "Khó": {"score": 0, "wave": 0}}}
    with open(path, "w", encoding="utf-8") as file:
        json.dump(old, file, ensure_ascii=False)
    storage = Storage(path)
    assert (storage.music_volume, storage.effects_volume, storage.muted) == (0.2, 0.4, True)
    assert storage.records == old["records"] and storage.tank == DEFAULT_TANK
    assert storage.record_tanks["Vừa"] == {"score": DEFAULT_TANK, "wave": DEFAULT_TANK}
    storage.add_result("Vừa", 400, 2, "scout")
    with open(path, encoding="utf-8") as file:
        new = json.load(file)
    assert new["records"] == {**old["records"], "Vừa": {"score": 400, "wave": 4}} # Bản game cũ vẫn đọc được phần này
    assert Storage(path).record_tanks["Vừa"] == {"score": "scout", "wave": DEFAULT_TANK}


@pytest.mark.parametrize("extra", ['"tank": "xe la"', '"tank": ["scout"]', '"tank": null, "record_tanks": 3', '"record_tanks": {"Dễ": [], "Vừa": {"score": 5, "wave": {}}}'])
def test_strange_tank_values_do_not_lose_records(path, extra):
    with open(path, "w", encoding="utf-8") as file:
        file.write('{"records": {"Vừa": {"score": 340, "wave": 4}}, ' + extra + "}")
    storage = Storage(path)
    assert storage.records["Vừa"] == {"score": 340, "wave": 4} and storage.tank == DEFAULT_TANK
    assert storage.record_tanks["Vừa"] == {"score": DEFAULT_TANK, "wave": DEFAULT_TANK}


def test_match_result_carries_the_tank_and_menu_shows_it(select):
    select.set_tank("scout")
    select.start()
    select.score, select.waves.number = 130, 3
    select.player.hp = 0
    select.update(Keys(), 16)
    assert select.storage.record_tanks[DEFAULT_DIFFICULTY] == {"score": "scout", "wave": "scout"}
    assert select.menu.get_record_text() == "Kỷ lục mức Vừa: 130 điểm, tới đợt 3/5 (Tốc Chiến)"
    select.storage.add_result("Vừa", 50, 4, "heavy")
    assert select.menu.get_record_text() == "Kỷ lục mức Vừa: 130 điểm (Tốc Chiến), tới đợt 4/5 (Thiết Giáp)"
