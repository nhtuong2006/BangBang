"""Kỷ lục riêng của chế độ vô tận và bảng kết quả của nó."""
import json

import pytest

from conftest import Keys
from maps import DEFAULT_MAP, MAPS
from menu import format_time
from settings import *
from storage import Storage
from test_endless import endless, path, picture, write  # noqa: F401

EMPTY = {name: {"score": 0, "wave": 0} for name in DIFFICULTIES}


def die(game, score, wave):
    game.score, game.waves.number = score, wave
    game.player.hp = 0
    game.update(Keys(), 16)
    assert game.game_state == "GAME_OVER"


# --- Lưu ---
@pytest.mark.parametrize("map_id", list(MAPS))
@pytest.mark.parametrize("difficulty", list(DIFFICULTIES))
def test_far_waves_survive_a_restart(path, map_id, difficulty):
    """Kỷ lục thường bị giới hạn ở số đợt của WAVES, kỷ lục vô tận thì không."""
    assert Storage(path).add_result(difficulty, 6400, 23, "scout", map_id, endless=True)
    storage = Storage(path)
    records, tanks = storage.get_records(map_id, endless=True)
    assert records[difficulty] == {"score": 6400, "wave": 23} and tanks[difficulty] == {"score": "scout", "wave": "scout"}
    for other in MAPS:
        assert storage.get_records(other)[0] == EMPTY # Không lẫn sang kỷ lục thường
        assert {name: record for name, record in storage.get_records(other, endless=True)[0].items() if (other, name) != (map_id, difficulty)} \
            == {name: record for name, record in EMPTY.items() if (other, name) != (map_id, difficulty)}


def test_score_and_wave_remember_their_own_tanks(path):
    storage = Storage(path)
    assert storage.add_result("Vừa", 900, 7, "heavy", endless=True)
    assert storage.add_result("Vừa", 800, 9, "scout", endless=True)
    assert not storage.add_result("Vừa", 900, 9, "marksman", endless=True)
    records, tanks = Storage(path).get_records(DEFAULT_MAP, endless=True)
    assert records["Vừa"] == {"score": 900, "wave": 9} and tanks["Vừa"] == {"score": "heavy", "wave": "scout"}


def test_normal_records_do_not_touch_the_endless_ones(path):
    Storage(path).add_result("Vừa", 700, 5, "heavy")
    storage = Storage(path)
    assert storage.records["Vừa"] == {"score": 700, "wave": 5}
    assert storage.get_records(DEFAULT_MAP, endless=True)[0] == EMPTY


def test_far_wave_is_still_refused_in_a_normal_record(path):
    write(path, {"records": {"Vừa": {"score": 90, "wave": 12}}})
    assert Storage(path).records["Vừa"] == {"score": 90, "wave": 0}


def test_old_save_reads_and_keeps_everything(path):
    """File của bản 1.2: chưa có mục vô tận."""
    old = {"music": 0.2, "effects": 0.4, "muted": True, "tank": "scout", "difficulty": "Khó", "map": "city", "tutorial_done": True,
           "records": {**EMPTY, "Dễ": {"score": 700, "wave": 5}}, "record_tanks": {name: {"score": "heavy", "wave": "scout"} for name in DIFFICULTIES},
           "map_records": {"desert": {"records": {**EMPTY, "Khó": {"score": 90, "wave": 2}}, "record_tanks": {}}}}
    write(path, old)
    storage = Storage(path)
    assert storage.has_won and all(storage.get_records(name, endless=True)[0] == EMPTY for name in MAPS)
    storage.add_result("Khó", 1200, 11, "heavy", "city", endless=True)
    with open(path, encoding="utf-8") as file:
        new = json.load(file)
    assert {name: new[name] for name in old if name != "map_records"} == {name: value for name, value in old.items() if name != "map_records"}
    assert new["map_records"]["desert"]["records"] == old["map_records"]["desert"]["records"]
    assert Storage(path).get_records("city", endless=True)[0]["Khó"] == {"score": 1200, "wave": 11}


@pytest.mark.parametrize("value", [
    5, None, [], {"meadow": 3}, {"meadow": {"records": {"Vừa": {"score": "x", "wave": -4}}}}, {"meadow": {"records": {"Vừa": {"score": True, "wave": 10 ** 30}}}}])
def test_broken_endless_part_keeps_the_rest(path, value):
    write(path, {"records": {"Vừa": {"score": 340, "wave": 4}}, "endless_records": value})
    storage = Storage(path)
    assert storage.get_records(DEFAULT_MAP, endless=True)[0] == EMPTY and storage.records["Vừa"] == {"score": 340, "wave": 4}
    storage.save()


def test_endless_score_never_unlocks_anything(path):
    """Suy ra "đã thắng" từ điểm chỉ dành cho kỷ lục thường."""
    write(path, {"endless_records": {DEFAULT_MAP: {"records": {"Vừa": {"score": 5000, "wave": 20}}}}})
    assert not Storage(path).has_won


# --- Trong game ---
@pytest.mark.parametrize("leave", [lambda game: die(game, 1200, 12), lambda game: game.go_to_menu(), lambda game: game.quit(), lambda game: game.restart()])
def test_every_way_out_records_once(endless, leave):
    endless.score, endless.waves.number = 1200, 12
    leave(endless)
    records, tanks = endless.storage.get_records(endless.map.id, endless=True)
    assert records[DEFAULT_DIFFICULTY] == {"score": 1200, "wave": 12} and tanks[DEFAULT_DIFFICULTY]["wave"] == endless.player.kind.id
    assert endless.storage.records == EMPTY


def test_new_record_is_announced_only_when_beaten(endless):
    die(endless, 1200, 12)
    assert endless.is_new_record
    endless.start()
    die(endless, 1100, 11)
    assert not endless.is_new_record


def test_text_follows_the_mode_and_has_no_limit(endless):
    die(endless, 1200, 12)
    text = endless.menu.get_record_text()
    assert text == "Kỷ lục vô tận mức Vừa: 1200 điểm, tới đợt 12 (Cân Bằng)"
    endless.go_to_menu()
    assert endless.menu.get_record_text() == "Chưa có kỷ lục mức Vừa"
    assert endless.menu.get_record_text(endless=True) == text


@pytest.mark.parametrize("open_screen", [lambda game: None, lambda game: game.choose_endless()])
def test_menus_show_the_endless_record(game, open_screen):
    game.storage.has_won = True
    game.game_state = "START_MENU"
    open_screen(game)
    before = picture(game)
    game.storage.add_result(DEFAULT_DIFFICULTY, 1200, 12, endless=True)
    assert picture(game) != before


def test_menu_hides_the_endless_record_while_locked(game):
    game.game_state = "START_MENU"
    before = picture(game)
    game.storage.add_result(DEFAULT_DIFFICULTY, 1200, 12, endless=True)
    assert picture(game) == before


# --- Bảng kết quả ---
@pytest.mark.parametrize("milliseconds, text", [(0, "0:00"), (59999, "0:59"), (60000, "1:00"), (754000, "12:34"), (3723000, "1:02:03")])
def test_time_format(milliseconds, text):
    assert format_time(milliseconds) == text


def test_survival_time_only_counts_play(endless):
    """Lúc tạm dừng, chọn nâng cấp, đếm ngược và xem bảng kết quả đều không tính."""
    for _ in range(100):
        endless.update(Keys(), 20)
    for state in ("PAUSED", "UPGRADE"):
        endless.game_state = state
        endless.update(Keys(), 5000)
    endless.game_state = "PLAYING"
    die(endless, 100, 3)
    endless.update(Keys(), 9000)
    assert dict((label, value) for label, value, _ in endless.menu.get_result())["Thời gian"] == "0:02"


def test_result_lists_enemies_and_bosses(endless):
    endless.enemies_killed, endless.bosses_killed = 57, 2
    die(endless, 900, 12)
    result = {label: value for label, value, _ in endless.menu.get_result()}
    assert result == {"Điểm": "900", "Tới đợt": "12", "Thời gian": "0:00", "Địch hạ": "57", "Boss hạ": "2", "Độ khó": "Vừa"}


def test_normal_result_is_unchanged(game):
    game.score, game.waves.number, game.enemies_killed = 130, 3, 13
    assert [(label, value) for label, value, _ in game.menu.get_result()] == [("Điểm", "130"), ("Tới đợt", "3/5"), ("Đã hạ", "13"), ("Độ khó", "Vừa")]


def test_long_result_stays_inside_the_panel(endless, monkeypatch):
    """Điểm sáu chữ số và ván hơn một tiếng vẫn không đè lên nhau."""
    import menu
    placed = []
    monkeypatch.setattr(menu, "blit_center", lambda screen, image, center: placed.append(image.get_rect(center=center)))
    monkeypatch.setattr(endless.menu, "get_result", lambda: [(label, "1:02:03" if label == "Thời gian" else "123450", WHITE) for label in
                                                             ("Điểm", "Tới đợt", "Thời gian", "Địch hạ", "Boss hạ", "Độ khó")])
    endless.menu.draw_result(endless.screen, 300)
    assert len(placed) == 12
    for i, rect in enumerate(placed):
        assert WIDTH // 2 - 245 <= rect.left and rect.right <= WIDTH // 2 + 245
        assert rect.collidelist(placed[i + 1:]) == -1
