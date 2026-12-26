"""Lưu cài đặt và kỷ lục vào một file JSON trong thư mục người dùng. File thiếu hoặc hỏng thì dùng mặc định."""
import json
import math
import os
import sys
from settings import *


def get_save_path():
    if sys.platform == "win32":
        base = os.environ.get("APPDATA") or os.path.expanduser("~")
    elif sys.platform == "darwin":
        base = os.path.expanduser("~/Library/Application Support")
    else:
        base = os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share")
    return os.path.join(base, "BangBang", "save.json")


def _number(value, low, high, default):
    """value nếu là số trong khoảng cho phép, không thì default."""
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        return default
    return value if low <= value <= high else default


class Storage:
    """path=None: chỉ giữ trong bộ nhớ, dùng cho test và các công cụ để không đụng tới file thật."""

    def __init__(self, path=None):
        self.path = path
        data = self._read()
        self.music_volume = _number(data.get("music"), 0, 1, DEFAULT_MUSIC_VOLUME)
        self.effects_volume = _number(data.get("effects"), 0, 1, DEFAULT_EFFECTS_VOLUME)
        self.muted = data.get("muted") is True
        saved = data.get("records")
        saved = saved if isinstance(saved, dict) else {}
        self.records = {}
        for name in DIFFICULTIES:
            record = saved.get(name)
            record = record if isinstance(record, dict) else {}
            self.records[name] = {"score": int(_number(record.get("score"), 0, 10 ** 9, 0)),
                                  "wave": int(_number(record.get("wave"), 0, len(WAVES), 0))}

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
        data = {"music": round(self.music_volume, 2), "effects": round(self.effects_volume, 2), "muted": self.muted, "records": self.records}
        temporary = self.path + ".tmp"
        try:
            os.makedirs(os.path.dirname(self.path), exist_ok=True)
            with open(temporary, "w", encoding="utf-8") as file:
                json.dump(data, file, ensure_ascii=False, indent=2)
            os.replace(temporary, self.path) # Thay cả file một lần: mất điện giữa chừng vẫn còn bản cũ
        except OSError as error:
            print(f"Cảnh báo: Không lưu được cài đặt ({error}).")

    def add_result(self, difficulty, score, wave):
        """Ghi nhận một ván. True nếu phá kỷ lục điểm hoặc tới đợt xa hơn trước."""
        record = self.records[difficulty]
        # Ván đầu tiên luôn tới đợt 1, chưa phải thành tích
        is_new = score > record["score"] or wave > max(1, record["wave"])
        if is_new or wave > record["wave"]:
            record["score"], record["wave"] = max(score, record["score"]), max(wave, record["wave"])
            self.save()
        return is_new
