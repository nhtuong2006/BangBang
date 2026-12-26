"""Phần đóng gói: đủ ảnh, icon đúng định dạng. Việc tạo .exe thật thì chạy build.bat."""
import glob
import io
import os
import re
import struct
import sys

import pygame

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import build_exe
from icon import build_icon


def test_exactly_the_images_the_game_uses_are_packed():
    used = set()
    for path in glob.glob(os.path.join(ROOT, "*.py")):
        with open(path, encoding="utf-8") as file:
            for name in re.findall(r"[\w{}]+\.png", file.read()):
                used |= {name.replace("{i}", str(i)) for i in range(1, 9)}
    assert set(build_exe.IMAGES) == used
    assert all(os.path.exists(os.path.join(ROOT, name)) for name in used)


def test_icon_file_holds_every_size(screen, tmp_path):
    path = tmp_path / "icon.ico"
    build_exe.write_ico(str(path))
    data = path.read_bytes()
    reserved, kind, count = struct.unpack_from("<HHH", data)
    assert (reserved, kind, count) == (0, 1, len(build_exe.ICON_SIZES))
    for i, size in enumerate(build_exe.ICON_SIZES):
        width, height, *_, length, offset = struct.unpack_from("<BBBBHHII", data, 6 + 16 * i)
        assert (width or 256, height or 256) == (size, size)
        assert pygame.image.load(io.BytesIO(data[offset:offset + length]), "icon.png").get_size() == (size, size)


def test_icon_shows_a_tank(screen):
    icon = build_icon(256)
    assert icon.get_at((0, 0)).a == 0
    assert icon.get_at((128, 128))[:3] != icon.get_at((20, 128))[:3]
