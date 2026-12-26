"""Chọn map ở màn chọn tank, nhớ map lần trước và kỷ lục riêng cho từng map."""
import json
import math
import os
import random
import sys
from dataclasses import replace

import pygame
import pytest

import map_cards
from conftest import Keys
from main import Game
from maps import DEFAULT_MAP, MAPS
from settings import *
from storage import Storage
from test_menu import click

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))

ALL = list(MAPS)
OTHERS = [name for name in ALL if name != DEFAULT_MAP]
EMPTY = {name: {"score": 0, "wave": 0} for name in DIFFICULTIES}


@pytest.fixture
def path(tmp_path):
    return str(tmp_path / "save.json")


@pytest.fixture
def select(game):
    game.game_state = "TANK_SELECT"
    return game


def key(game, code):
    game.handle_event(pygame.event.Event(pygame.KEYDOWN, key=code))


def write(path, data):
    with open(path, "w", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False)


# --- Chọn ---
@pytest.mark.parametrize("name", ALL)
def test_click_a_map_then_enter_the_match(select, name):
    click(select, MAPS[name].name)
    assert select.chosen_map == name and select.game_state == "TANK_SELECT"
    click(select, "Vào trận")
    assert select.game_state == "PLAYING" and select.map is MAPS[name]
    assert (select.player.x, select.player.y) == MAPS[name].start
    if name != DEFAULT_MAP: # Đồng Cỏ là map đang nạp sẵn, fixture game đã bỏ hết tường của nó
        assert [tuple(wall.rect) for wall in select.walls] == list(MAPS[name].walls)
        assert [tuple(bush.rect) for bush in select.bushes] == list(MAPS[name].bushes)
        assert select.nav.walls is select.walls


def test_up_and_down_keys_wrap_around_and_keep_the_tank(select):
    tank, seen = select.tank, []
    for _ in ALL:
        key(select, pygame.K_DOWN)
        seen.append(select.chosen_map)
    assert seen == ALL[1:] + ALL[:1]
    key(select, pygame.K_UP)
    assert select.chosen_map == ALL[-1] and select.tank == tank


def test_tank_choice_is_kept_on_another_map(select):
    select.set_tank("scout")
    select.set_map(OTHERS[0])
    select.start()
    assert select.player.kind.id == "scout" and select.map.id == OTHERS[0]


def test_choosing_a_map_does_not_touch_the_loaded_one(select):
    """Chỉ đổi khi vào trận: bấm qua lại giữa các map không phải dựng lại gì."""
    before = select.map, select.walls
    select.set_map(OTHERS[0])
    assert (select.map, select.walls) == before


def test_playing_again_stays_on_the_same_map(select):
    select.set_map(OTHERS[-1])
    select.start()
    walls = select.walls
    select.restart()
    assert select.map.id == OTHERS[-1] and select.walls is walls
    select.player.hp = 0
    select.update(Keys(), 16)
    key(select, pygame.K_r)
    assert select.game_state == "PLAYING" and select.map.id == OTHERS[-1]


def test_a_match_can_be_played_on_every_map(screen):
    for name in ALL:
        game = Game(screen, random.Random(3))
        game.set_map(name)
        game.start()
        for _ in range(300):
            game.update(Keys(pygame.K_d, firing=True), 1000 / FPS)
        game.draw()
        assert game.enemies_spawned > 0


# --- Hình ---
def test_every_map_has_its_own_thumbnail(select):
    pictures = {pygame.image.tobytes(map_cards.get_thumbnail(game_map, (176, 132)), "RGB") for game_map in MAPS.values()}
    assert len(pictures) == len(MAPS)


def test_thumbnail_is_drawn_from_the_map_data(screen):
    empty = replace(MAPS[OTHERS[0]], id="empty", walls=(), bushes=())
    full = MAPS[OTHERS[0]]
    assert pygame.image.tobytes(map_cards.draw_map(empty), "RGB") != pygame.image.tobytes(map_cards.draw_map(full), "RGB")


def test_thumbnail_does_not_disturb_the_match(screen):
    before = random.getstate()
    map_cards.draw_map(MAPS[DEFAULT_MAP])
    assert random.getstate() == before


@pytest.mark.parametrize("extra", [1, 2, 3])
def test_more_maps_still_fit(select, monkeypatch, extra):
    for i in range(extra):
        monkeypatch.setitem(MAPS, f"new{i}", replace(MAPS[DEFAULT_MAP], id=f"new{i}", name=f"Map Mới {i}"))
    cards = map_cards.build_map_cards(None, lambda: "new0")
    assert len(cards) == len(MAPS)
    others = [button.rect for button in select.menu.buttons["TANK_SELECT"] if button.label not in {m.name for m in MAPS.values()}]
    for i, card in enumerate(cards):
        assert select.screen.get_rect().contains(card.rect)
        assert card.rect.collidelist([c.rect for c in cards[i + 1:]] + others) == -1
        card.draw(select.screen, False, False)


# --- Nhớ map ---
def test_last_map_is_remembered(screen, path):
    game = Game(screen, storage=Storage(path))
    assert game.chosen_map == DEFAULT_MAP
    game.set_map(OTHERS[0])
    game.start()
    again = Game(screen, storage=Storage(path))
    assert again.chosen_map == OTHERS[0]
    again.start()
    assert again.map.id == OTHERS[0]


@pytest.mark.parametrize("value", ["sao hoa", None, 5, ["desert"]])
def test_strange_map_falls_back_and_keeps_the_rest(path, value):
    write(path, {"map": value, "map_records": value, "tank": "scout", "records": {"Vừa": {"score": 340, "wave": 4}}})
    storage = Storage(path)
    assert storage.map == DEFAULT_MAP and storage.tank == "scout" and storage.records["Vừa"] == {"score": 340, "wave": 4}
    assert all(storage.get_records(name)[0] == EMPTY for name in OTHERS)


# --- Kỷ lục ---
def test_old_records_become_the_first_map(path):
    """File của bản 1.1: mọi kỷ lục và tank đã dùng thành của Đồng Cỏ, map mới bắt đầu từ số không."""
    old = {"music": 0.2, "effects": 0.4, "muted": True, "tank": "heavy", "difficulty": "Khó", "tutorial_done": True,
           "records": {"Dễ": {"score": 700, "wave": 5}, "Vừa": {"score": 340, "wave": 4}, "Khó": {"score": 90, "wave": 2}},
           "record_tanks": {"Dễ": {"score": "scout", "wave": "heavy"}, "Vừa": {"score": "marksman", "wave": "marksman"}, "Khó": {"score": "balanced", "wave": "heavy"}}}
    write(path, old)
    storage = Storage(path)
    assert storage.get_records(DEFAULT_MAP) == (old["records"], old["record_tanks"])
    for name in OTHERS:
        assert storage.get_records(name)[0] == EMPTY
        storage.add_result("Vừa", 999, 5, "scout", name)
    with open(path, encoding="utf-8") as file:
        new = json.load(file)
    assert {name: new[name] for name in old} == old # Không mất gì, và bản 1.1 vẫn đọc được phần của nó


@pytest.mark.parametrize("name", OTHERS)
def test_each_map_keeps_its_own_records(path, name):
    storage = Storage(path)
    assert storage.add_result("Vừa", 50, 2, "heavy", name)
    assert not storage.add_result("Vừa", 40, 2, "scout", name)
    for s in (storage, Storage(path)):
        records, tanks = s.get_records(name)
        assert records["Vừa"] == {"score": 50, "wave": 2} and records["Khó"] == {"score": 0, "wave": 0}
        assert tanks["Vừa"] == {"score": "heavy", "wave": "heavy"}
        assert all(s.get_records(other)[0] == EMPTY for other in ALL if other != name)


def test_broken_records_of_one_map_keep_the_others(path):
    good = {"records": {"Dễ": {"score": 10, "wave": 2}}}
    write(path, {"map_records": {OTHERS[0]: 5, OTHERS[1]: good}})
    storage = Storage(path)
    assert storage.get_records(OTHERS[0])[0] == EMPTY and storage.get_records(OTHERS[1])[0]["Dễ"] == {"score": 10, "wave": 2}


def test_result_goes_to_the_map_being_played(select):
    select.set_map(OTHERS[0])
    select.start()
    select.score, select.waves.number = 130, 3
    select.player.hp = 0
    select.update(Keys(), 16)
    assert select.is_new_record and "130" in select.menu.get_record_text()
    assert select.storage.get_records(OTHERS[0])[0][DEFAULT_DIFFICULTY] == {"score": 130, "wave": 3}
    assert select.storage.records == EMPTY
    select.go_to_menu()
    select.set_map(DEFAULT_MAP)
    assert "Chưa có kỷ lục" in select.menu.get_record_text()


def test_crash_report_names_the_map(select):
    select.set_map(OTHERS[0])
    select.start()
    assert MAPS[OTHERS[0]].name in select.describe_match()


# --- Giả lập ---
def test_simulation_accepts_a_map_by_id_or_name():
    from simulate import split_map
    assert split_map(["20"]) == (["20"], DEFAULT_MAP)
    for game_map in MAPS.values():
        assert split_map(["tanks", "30", game_map.id]) == (["tanks", "30"], game_map.id)
        assert split_map([game_map.name.lower(), "20"]) == (["20"], game_map.id)


def test_simulation_starts_on_the_chosen_map():
    from simulate import new_game
    for game_map in MAPS.values():
        game = new_game(1, "Vừa", "heavy", game_map.id)
        assert game.map is game_map and math.dist((game.player.x, game.player.y), game_map.start) < 5 and game.player.kind.id == "heavy"
