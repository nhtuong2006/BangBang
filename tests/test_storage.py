"""Lưu cài đặt, kỷ lục, thanh âm lượng trong menu."""
import json

import pygame
import pytest

import main
from conftest import Keys
from settings import *
from storage import Storage


@pytest.fixture
def path(tmp_path):
    return str(tmp_path / "thu muc moi" / "save.json")


def test_round_trip(path):
    first = Storage(path)
    first.music_volume, first.effects_volume, first.muted = 0.25, 0.6, True
    assert first.add_result("Khó", 120, 3)
    second = Storage(path)
    assert (second.music_volume, second.effects_volume, second.muted) == (0.25, 0.6, True)
    assert second.records["Khó"] == {"score": 120, "wave": 3}
    assert second.records["Dễ"] == {"score": 0, "wave": 0}


@pytest.mark.parametrize("content", [
    "", "{", "[1, 2]", "null", "chữ linh tinh", '{"music": "to", "effects": null, "records": 5}', '{"music": 7, "effects": -1, "muted": "co"}',
    '{"music": NaN, "effects": Infinity}', '{"records": {"Vừa": [], "Khó": {"score": "x", "wave": 99}, "Lạ": {"score": 5}}}', "[" * 100000,
])
def test_broken_file_falls_back_to_defaults(path, content):
    Storage(path).save()
    with open(path, "w", encoding="utf-8") as file:
        file.write(content)
    storage = Storage(path)
    assert (storage.music_volume, storage.effects_volume, storage.muted) == (DEFAULT_MUSIC_VOLUME, DEFAULT_EFFECTS_VOLUME, False)
    assert storage.records == {name: {"score": 0, "wave": 0} for name in DIFFICULTIES}
    storage.save() # Ghi lại được bình thường
    assert Storage(path).records == storage.records


def test_binary_garbage(path):
    Storage(path).save()
    with open(path, "wb") as file:
        file.write(bytes(range(256)))
    assert Storage(path).music_volume == DEFAULT_MUSIC_VOLUME


def test_one_bad_value_keeps_the_rest(path):
    Storage(path).save()
    with open(path, "w", encoding="utf-8") as file:
        json.dump({"music": "to", "effects": 0.3, "records": {"Dễ": {"score": 90, "wave": 2}, "Vừa": 1}}, file)
    storage = Storage(path)
    assert (storage.music_volume, storage.effects_volume) == (DEFAULT_MUSIC_VOLUME, 0.3)
    assert storage.records["Dễ"] == {"score": 90, "wave": 2}


def test_unwritable_place_does_not_crash(tmp_path):
    (tmp_path / "file").write_text("x")
    Storage(str(tmp_path / "file" / "save.json")).save()


def test_records_only_go_up_and_are_separate():
    storage = Storage()
    assert not storage.add_result("Vừa", 0, 1)      # Chết ngay từ đầu không phải kỷ lục
    assert storage.add_result("Vừa", 50, 2)
    assert not storage.add_result("Vừa", 50, 2)
    assert not storage.add_result("Vừa", 10, 1)
    assert storage.add_result("Vừa", 20, 3)         # Ít điểm hơn nhưng đi xa hơn
    assert storage.records["Vừa"] == {"score": 50, "wave": 3} and storage.records["Khó"]["score"] == 0


# --- Trong game ---

def test_tests_and_tools_never_touch_the_real_file(game):
    assert game.storage.path is None


def test_game_over_records_the_result_once(game):
    game.score, game.waves.number = 130, 3
    game.player.hp = 0
    game.update(Keys(), 16)
    assert game.game_state == "GAME_OVER" and game.is_new_record
    assert game.storage.records[DEFAULT_DIFFICULTY] == {"score": 130, "wave": 3}
    game.go_to_menu()
    assert game.is_new_record
    game.start()
    assert not game.is_new_record


@pytest.mark.parametrize("leave", ["go_to_menu", "quit"])
def test_leaving_halfway_still_counts(game, leave):
    game.score, game.waves.number, game.game_state = 70, 2, "PAUSED"
    getattr(game, leave)()
    assert game.storage.records[DEFAULT_DIFFICULTY] == {"score": 70, "wave": 2}


def test_result_screen_differs_for_a_new_record(game):
    def picture(is_new):
        game.game_state, game.end_time, game.is_new_record = "GAME_OVER", END_SCREEN_DELAY, is_new
        game.draw()
        return pygame.image.tobytes(game.screen, "RGB")
    assert picture(True) != picture(False)


def test_menu_shows_record_of_the_chosen_difficulty(game):
    game.game_state = "START_MENU"
    before = game.menu.get_record_text()
    game.storage.add_result("Khó", 210, 4)
    assert game.menu.get_record_text() == before
    game.set_difficulty("Khó")
    assert "210" in game.menu.get_record_text() and "4/5" in game.menu.get_record_text()


def mouse(kind, position):
    extra = {"rel": (0, 0), "buttons": (1, 0, 0)} if kind == pygame.MOUSEMOTION else {"button": 1}
    return pygame.event.Event(kind, pos=position, **extra)


@pytest.mark.parametrize("state", ["START_MENU", "PAUSED"])
@pytest.mark.parametrize("index, attribute", [(0, "music_volume"), (1, "effects_volume")])
def test_dragging_a_slider_changes_and_saves(game, path, state, index, attribute):
    game.storage.path = path
    game.game_state = state
    track = game.menu.get_sliders()[index].track
    game.handle_event(mouse(pygame.MOUSEBUTTONDOWN, track.midleft))
    assert getattr(game.storage, attribute) == 0
    game.handle_event(mouse(pygame.MOUSEMOTION, (track.right + 300, track.y + 90))) # Kéo trượt ra ngoài vẫn theo
    assert getattr(game.storage, attribute) == 1
    game.handle_event(mouse(pygame.MOUSEMOTION, track.center))
    game.handle_event(mouse(pygame.MOUSEBUTTONUP, track.center))
    assert getattr(game.storage, attribute) == pytest.approx(0.5, abs=0.02)
    assert getattr(Storage(path), attribute) == pytest.approx(0.5, abs=0.02)
    game.handle_event(mouse(pygame.MOUSEMOTION, track.midleft)) # Đã nhả chuột
    assert getattr(game.storage, attribute) == pytest.approx(0.5, abs=0.02)
    assert game.game_state == state


@pytest.mark.parametrize("state", ["PLAYING", "GAME_OVER", "VICTORY"])
def test_no_sliders_elsewhere(game, state):
    game.game_state = state
    assert game.menu.get_sliders() == []


@pytest.mark.parametrize("state", ["START_MENU", "PAUSED"])
def test_controls_do_not_overlap(game, state):
    game.game_state = state
    rects = [button.rect for button in game.menu.get_buttons()] + [slider.area for slider in game.menu.get_sliders()]
    assert len(rects) >= 5
    for i, rect in enumerate(rects):
        assert pygame.Rect(0, 0, WIDTH, HEIGHT).contains(rect)
        assert rect.collidelist(rects[i + 1:]) == -1


def test_mute_is_saved(game, path):
    game.storage.path = path
    game.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_m))
    assert Storage(path).muted


def test_hover_and_click_sounds(game, monkeypatch):
    heard = []
    monkeypatch.setattr(game.audio, "play", lambda name, *args: heard.append(name))
    game.game_state = "PAUSED"
    button = game.menu.get_buttons()[0]
    for _ in range(3):
        game.handle_event(mouse(pygame.MOUSEMOTION, button.rect.center))
    assert heard == ["ui_hover"]
    game.handle_event(mouse(pygame.MOUSEBUTTONDOWN, button.rect.center))
    game.handle_event(mouse(pygame.MOUSEBUTTONUP, button.rect.center))
    assert heard == ["ui_hover", "ui_click"]
