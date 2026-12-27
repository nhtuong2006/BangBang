"""Lưu cài đặt và kỷ lục vào một file JSON trong thư mục người dùng. File thiếu hoặc hỏng thì dùng mặc định."""
import json
import math
import os
import sys
from maps import DEFAULT_MAP, MAPS
from settings import *

# Điểm cao nhất của một ván mà boss chưa chết. File của bản 1.2 trở về trước không ghi đã thắng chưa: kỷ lục cao hơn
# mức này thì chắc chắn đã hạ boss, còn "tới đợt 5" thì chưa nói lên điều gì
SCORE_WITHOUT_BOSS = (TOTAL_ENEMIES - 1 + BOSS_SUMMONS) * SCORE_PER_KILL
MAX_ENDLESS_WAVE = 10 ** 6 # Vô tận không có đợt cuối, chỉ chặn số vô lý trong file hỏng


def get_save_path():
    if sys.platform == "win32":
        base = os.environ.get("APPDATA") or os.path.expanduser("~")
    elif sys.platform == "darwin":
        base = os.path.expanduser("~/Library/Application Support")
    else:
        base = os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share")
    return os.path.join(base, "BangBang", "save.json")


def get_crash_path():
    return os.path.join(os.path.dirname(get_save_path()), "crash.log")


def _number(value, low, high, default):
    """value nếu là số trong khoảng cho phép, không thì default."""
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        return default
    return value if low <= value <= high else default


def _choice(value, choices, default):
    return value if isinstance(value, str) and value in choices else default


def _tank(value, default=DEFAULT_TANK):
    return _choice(value, TANKS, default)


def _dict(value):
    return value if isinstance(value, dict) else {}


def _read_records(data, last_wave=len(WAVES)):
    """(kỷ lục, tank đã lập kỷ lục) của từng độ khó. Mục nào thiếu hoặc hỏng thì tính là chưa có.

    Điểm cao nhất và đợt xa nhất có thể do hai tank khác nhau. Để tank riêng khỏi kỷ lục nên file cũ vẫn đọc được,
    và bản game cũ cũng đọc được file mới. File cũ chưa ghi tank: hồi đó chỉ có Cân Bằng.
    last_wave: đợt xa nhất có thể có, số lớn hơn là file hỏng.
    """
    saved, used = _dict(data.get("records")), _dict(data.get("record_tanks"))
    records, tanks = {}, {}
    for name in DIFFICULTIES:
        record, tank = _dict(saved.get(name)), _dict(used.get(name))
        records[name] = {"score": int(_number(record.get("score"), 0, 10 ** 9, 0)),
                         "wave": int(_number(record.get("wave"), 0, last_wave, 0))}
        tanks[name] = {"score": _tank(tank.get("score")), "wave": _tank(tank.get("wave"))}
    return records, tanks


def _write_records(maps):
    return {name: {"records": records, "record_tanks": tanks} for name, (records, tanks) in maps.items()}


class Storage:
    """path=None: chỉ giữ trong bộ nhớ, dùng cho test và các công cụ để không đụng tới file thật."""

    def __init__(self, path=None):
        self.path = path
        is_new = path is not None and not os.path.exists(path) # Người mở game lần đầu
        data = self._read()
        self.music_volume = _number(data.get("music"), 0, 1, DEFAULT_MUSIC_VOLUME)
        self.effects_volume = _number(data.get("effects"), 0, 1, DEFAULT_EFFECTS_VOLUME)
        self.muted = data.get("muted") is True
        self.tank = _tank(data.get("tank"), FIRST_TANK if is_new else DEFAULT_TANK) # Tank và độ khó chọn lần trước
        self.difficulty = _choice(data.get("difficulty"), DIFFICULTIES, FIRST_DIFFICULTY if is_new else DEFAULT_DIFFICULTY)
        self.map = _choice(data.get("map"), MAPS, DEFAULT_MAP)
        # Đã xem gợi ý của ván đầu tiên chưa. File cũ chưa có mục này: người đó đã biết chơi rồi
        self.tutorial_done = data.get("tutorial_done", not is_new) is not False
        # Kỷ lục của Đồng Cỏ nằm nguyên chỗ cũ trong file, từ hồi game mới có một map. Map khác nằm trong map_records
        self.records, self.record_tanks = _read_records(data)
        saved = _dict(data.get("map_records"))
        self.map_records = {name: _read_records(_dict(saved.get(name))) for name in MAPS if name != DEFAULT_MAP}
        # Kỷ lục vô tận để riêng, map nào cũng nằm ở đây. File của bản 1.2 trở về trước chưa có mục này
        saved = _dict(data.get("endless_records"))
        self.endless_records = {name: _read_records(_dict(saved.get(name)), MAX_ENDLESS_WAVE) for name in MAPS}
        # Đã thắng chế độ thường lần nào chưa, để mở chế độ vô tận
        self.has_won = data["has_won"] is True if "has_won" in data else any(
            record["score"] > SCORE_WITHOUT_BOSS for name in MAPS for record in self.get_records(name)[0].values())

    def _read(self):
        if self.path is None:
            return {}
        try:
            with open(self.path, encoding="utf-8") as file:
                data = json.load(file)
        except (OSError, ValueError, RecursionError):
            return {}
        return data if isinstance(data, dict) else {}

    def save(self):
        if self.path is None:
            return
        data = {"music": round(self.music_volume, 2), "effects": round(self.effects_volume, 2), "muted": self.muted, "tank": self.tank,
                "difficulty": self.difficulty, "map": self.map, "tutorial_done": self.tutorial_done, "has_won": self.has_won,
                "records": self.records, "record_tanks": self.record_tanks,
                "map_records": _write_records(self.map_records), "endless_records": _write_records(self.endless_records)}
        temporary = self.path + ".tmp"
        try:
            os.makedirs(os.path.dirname(self.path), exist_ok=True)
            with open(temporary, "w", encoding="utf-8") as file:
                json.dump(data, file, ensure_ascii=False, indent=2)
            os.replace(temporary, self.path) # Thay cả file một lần: mất điện giữa chừng vẫn còn bản cũ
        except OSError as error:
            print(f"Cảnh báo: Không lưu được cài đặt ({error}).")

    def set_tank(self, tank):
        if tank != self.tank:
            self.tank = tank
            self.save()

    def set_difficulty(self, difficulty):
        if difficulty != self.difficulty:
            self.difficulty = difficulty
            self.save()

    def set_map(self, name):
        if name != self.map:
            self.map = name
            self.save()

    def finish_tutorial(self):
        if not self.tutorial_done:
            self.tutorial_done = True
            self.save()

    def add_win(self):
        """Vừa thắng chế độ thường. True nếu là lần đầu."""
        if self.has_won:
            return False
        self.has_won = True
        self.save()
        return True

    def get_records(self, map_id, endless=False):
        """(kỷ lục, tank đã lập kỷ lục) của một map ở chế độ thường hoặc vô tận, mỗi thứ chia theo độ khó."""
        if endless:
            return self.endless_records[map_id]
        return (self.records, self.record_tanks) if map_id == DEFAULT_MAP else self.map_records[map_id]

    def add_result(self, difficulty, score, wave, tank=DEFAULT_TANK, map_id=DEFAULT_MAP, endless=False):
        """Ghi nhận một ván. True nếu phá kỷ lục điểm hoặc tới đợt xa hơn trước ở map, độ khó và chế độ đó."""
        records, tanks = self.get_records(map_id, endless)
        record = records[difficulty]
        # Ván đầu tiên luôn tới đợt 1, chưa phải thành tích
        is_new = score > record["score"] or wave > max(1, record["wave"])
        if is_new or wave > record["wave"]:
            for name, value in (("score", score), ("wave", wave)):
                if value > record[name]:
                    record[name] = value
                    tanks[difficulty][name] = tank
            self.save()
        return is_new
