"""Ghi lỗi khi game sập."""
import json
import os
import subprocess
import sys

import pytest

import crash
from settings import *

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def fail(text="hỏng rồi"):
    try:
        raise ValueError(text)
    except ValueError as error:
        return error


def test_log_has_time_version_system_and_error(tmp_path):
    path = str(tmp_path / "thu muc moi" / "crash.log")
    for text in ("lỗi một", "lỗi hai"):
        assert crash.write_log(path, crash.describe(fail(text), "Màn hình: PLAYING"))
    log = open(path, encoding="utf-8").read()
    assert log.count("=====") == 4 and log.index("lỗi một") < log.index("lỗi hai")
    for part in (f"Bang Bang 2D {VERSION}", "Hệ điều hành: ", "Màn hình: PLAYING", "ValueError", "test_crash.py"):
        assert part in log


def test_home_folder_name_is_hidden(monkeypatch):
    monkeypatch.setattr(os.path, "expanduser", lambda path: "C:\\Users\\Nguyen Van A")
    text = crash.describe(fail("c:\\users\\nguyen van a\\game C:/Users/Nguyen Van A/x " + repr("C:\\Users\\Nguyen Van A\\y")))
    assert "nguyen van a" not in text.lower() and "~\\game ~/x" in text


def test_log_does_not_grow_forever(tmp_path, monkeypatch):
    monkeypatch.setattr(crash, "MAX_LOG_SIZE", 1000)
    path = str(tmp_path / "crash.log")
    for i in range(50):
        crash.write_log(path, f"lần {i} " + "ă" * 60 + "\n")
    data = open(path, "rb").read()
    assert len(data) <= 1000 and "lần 49" in data.decode("utf-8", "replace")


def test_player_is_told_even_when_the_log_cannot_be_written(tmp_path, monkeypatch):
    shown = []
    monkeypatch.setattr(crash, "show_message", shown.append)
    crash.report(fail(), str(tmp_path / "crash.log"))
    assert str(tmp_path / "crash.log") in shown[0]
    (tmp_path / "file").write_text("x")
    crash.report(fail(), str(tmp_path / "file" / "crash.log"))
    assert "ValueError: hỏng rồi" in shown[1]


@pytest.mark.parametrize("moment", ["playing", "starting"])
def test_real_program_reports_a_crash(tmp_path, moment):
    (tmp_path / "BangBang").mkdir()
    (tmp_path / "BangBang" / "save.json").write_text("{}") # Người đã chơi trước đây, không phải lần đầu mở game
    if moment == "playing":
        break_it = ("def draw(self):\n"
                    "    self.start(); self.score = 120; self.waves.number = 2\n"
                    "    raise RuntimeError('cố ý làm sập')\n"
                    "main.Game.draw = draw\n")
    else:
        break_it = "def init(self, *args, **kwargs):\n    raise RuntimeError('cố ý làm sập')\nmain.Game.__init__ = init\n"
    env = {**os.environ, "APPDATA": str(tmp_path), "XDG_DATA_HOME": str(tmp_path), "HOME": str(tmp_path), "PYTHONUTF8": "1"}
    result = subprocess.run([sys.executable, "-c", "import main\n" + break_it + "main.main()"], cwd=ROOT, env=env, capture_output=True, timeout=60)
    assert result.returncode == 1
    if sys.platform != "darwin":
        log = (tmp_path / "BangBang" / "crash.log").read_text(encoding="utf-8")
        assert "cố ý làm sập" in log and VERSION in log
        if moment == "playing": # Kỷ lục của ván đang chơi vẫn được giữ
            assert "Màn hình: PLAYING, tank balanced, mức Vừa, đợt 2" in log
            saved = json.loads((tmp_path / "BangBang" / "save.json").read_text(encoding="utf-8"))
            assert saved["records"]["Vừa"] == {"score": 120, "wave": 2}


def test_version_is_written_once_and_shown_in_the_menu(game, monkeypatch):
    import menu
    seen = []
    real = menu.get_outlined_text
    monkeypatch.setattr(menu, "get_outlined_text", lambda text, *args: seen.append(text) or real(text, *args))
    game.game_state = "START_MENU"
    game.draw()
    assert f"v{VERSION}" in seen
