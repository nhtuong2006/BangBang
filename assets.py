"""Nạp ảnh và cache lại để mỗi file chỉ đọc từ ổ đĩa một lần."""
import os
import pygame

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

_cache = {}


def load_image(name, size=None, alpha=True):
    """Trả về ảnh (đã co giãn theo size nếu có), hoặc None nếu thiếu file.

    Surface trả về được dùng chung: không vẽ đè hay set_alpha lên nó, hãy copy trước.
    """
    key = (name, size, alpha)
    if key not in _cache:
        if size is None:
            _cache[key] = _read(name, alpha)
        else:
            original = load_image(name, None, alpha)
            _cache[key] = pygame.transform.scale(original, size) if original else None
    return _cache[key]


def _read(name, alpha):
    try:
        image = pygame.image.load(os.path.join(BASE_DIR, name))
    except FileNotFoundError:
        print(f"Cảnh báo: Không tìm thấy ảnh {name}, dùng hình vẽ dự phòng.")
        return None
    return image.convert_alpha() if alpha else image.convert()


def clear_cache():
    _cache.clear()
