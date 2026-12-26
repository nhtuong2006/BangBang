"""Đóng gói game thành thư mục dist/BangBang và file dist/BangBang.zip. Thường được gọi từ build.bat.

Cần pygame và PyInstaller trong môi trường đang chạy.
"""
import io
import os
import struct
import subprocess
import sys
import zipfile

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "1"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import pygame

from icon import build_icon

NAME = "BangBang"
BUILD, DIST = os.path.join(ROOT, "build"), os.path.join(ROOT, "dist")
ICON_SIZES = (16, 24, 32, 48, 64, 128, 256)
# Liệt kê từng ảnh thay vì lấy hết *.png, để ảnh chụp để quên trong thư mục không lọt vào bản gửi bạn bè
IMAGES = [
    "bullet.png", "bullet_sniper.png", "bush1.png", "bush2.png", "bush3.png", "enemy_body.png", "enemy_turret.png", "follow.png", "ground_tile.png",
    "kamikaze_body.png", "player_body.png", "player_turret.png", "sniper_body.png", "track.png", "wall.png",
] + [f"explosion{i}.png" for i in range(1, 9)]

GUIDE = """BANG BANG 2D

CÁCH MỞ
1. Giải nén cả file .zip ra một thư mục (đừng chạy ngay trong file .zip).
2. Mở thư mục BangBang, bấm đúp vào BangBang.exe. Đừng tách BangBang.exe khỏi thư mục _internal.
3. Nếu Windows hiện bảng xanh "Windows protected your PC": bảng này hiện vì game không có chữ ký số.
   Nếu bạn tin người gửi thì bấm "More info" rồi "Run anyway".

PHÍM
Di chuyển: W A S D hoặc phím mũi tên      Ngắm: chuột      Bắn: chuột trái (giữ để bắn liên tục)
Kỹ năng: Space, E, Q, chuột phải (mỗi tank một bộ khác nhau, xem ở màn chọn tank)
Chọn tank: ← →      Chọn map: ↑ ↓      (hoặc bấm chuột vào thẻ)
Tạm dừng: ESC      Toàn màn hình: F11      Tắt tiếng: M
Xem hướng dẫn: H (ở menu hoặc lúc tạm dừng)      Chơi lại: R (lúc tạm dừng)

Kỷ lục và cài đặt nằm ở %APPDATA%\\BangBang\\save.json, chép bản game mới đè lên cũng không mất.
Nếu game gặp lỗi và tự đóng, hãy gửi file crash.log ở cùng chỗ đó cho tác giả.
"""


def write_ico(path):
    """File .ico gồm nhiều cỡ, mỗi cỡ là một ảnh PNG."""
    pictures = []
    for size in ICON_SIZES:
        data = io.BytesIO()
        pygame.image.save(build_icon(size), data, "icon.png")
        pictures.append(data.getvalue())
    offset = 6 + 16 * len(pictures)
    header, body = struct.pack("<HHH", 0, 1, len(pictures)), b""
    for size, data in zip(ICON_SIZES, pictures):
        header += struct.pack("<BBBBHHII", size % 256, size % 256, 0, 0, 1, 32, len(data), offset + len(body)) # 256 ghi là 0
        body += data
    with open(path, "wb") as file:
        file.write(header + body)


def run_pyinstaller(icon):
    command = [sys.executable, "-m", "PyInstaller", os.path.join(ROOT, "main.py"), "--name", NAME, "--onedir", "--windowed", "--noconfirm", "--clean",
               "--log-level", "WARN", "--icon", icon, "--distpath", DIST, "--workpath", BUILD, "--specpath", BUILD,
               "--exclude-module", "tkinter", "--exclude-module", "numpy"]
    for image in IMAGES:
        command += ["--add-data", os.path.join(ROOT, image) + os.pathsep + "."]
    command += ["--add-data", os.path.join(ROOT, "sounds") + os.pathsep + "sounds"]
    subprocess.run(command, check=True)


def make_zip(folder, path):
    """Mọi thứ nằm trong một thư mục BangBang để giải nén không bị vãi file ra ngoài."""
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for place, _, names in os.walk(folder):
            for name in names:
                file = os.path.join(place, name)
                archive.write(file, os.path.relpath(file, os.path.dirname(folder)))


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    missing = [name for name in (*IMAGES, "sounds") if not os.path.exists(os.path.join(ROOT, name))]
    if missing:
        sys.exit(f"Thiếu file: {', '.join(missing)}")
    pygame.init()
    pygame.display.set_mode((1, 1))
    os.makedirs(BUILD, exist_ok=True)
    icon = os.path.join(BUILD, "icon.ico")
    write_ico(icon)
    run_pyinstaller(icon)

    folder, archive = os.path.join(DIST, NAME), os.path.join(DIST, NAME + ".zip")
    with open(os.path.join(folder, "HUONG_DAN.txt"), "w", encoding="utf-8-sig", newline="\r\n") as file:
        file.write(GUIDE)
    make_zip(folder, archive)
    size = sum(os.path.getsize(os.path.join(place, name)) for place, _, names in os.walk(folder) for name in names)
    print(f"\nXong.\n  Chơi thử:     {os.path.join(folder, NAME + '.exe')}  ({size / 1e6:.0f} MB)\n"
          f"  Gửi bạn bè:   {archive}  ({os.path.getsize(archive) / 1e6:.0f} MB)")


if __name__ == "__main__":
    main()
