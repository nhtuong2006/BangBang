"""Ghi lại lỗi làm game sập vào crash.log (cạnh save.json) rồi báo cho người chơi biết file nằm ở đâu."""
import datetime
import os
import platform
import sys
import traceback
from settings import VERSION

MAX_LOG_SIZE = 200_000  # Byte. Dài quá thì bỏ bớt phần cũ nhất


def hide_home(text):
    """Thay thư mục cá nhân bằng ~ để người chơi gửi file đi mà không lộ tên đăng nhập Windows."""
    home = os.path.expanduser("~")
    if len(home) < 4: # Không có thư mục riêng, ví dụ "/" hoặc "C:\\"
        return text
    for form in (home.replace("\\", "\\\\"), home, home.replace("\\", "/")):
        start = text.lower().find(form.lower())
        while start != -1:
            text = text[:start] + "~" + text[start + len(form):]
            start = text.lower().find(form.lower(), start)
    return text


def describe(error, details=""):
    """Nội dung một lần ghi lỗi."""
    lines = [f"===== {datetime.datetime.now():%Y-%m-%d %H:%M:%S} =====",
             f"Bang Bang 2D {VERSION} ({'bản .exe' if getattr(sys, 'frozen', False) else 'chạy từ mã nguồn'})",
             f"Hệ điều hành: {platform.platform()}, Python {platform.python_version()}"]
    if details:
        lines.append(details)
    return hide_home("\n".join(lines) + "\n" + "".join(traceback.format_exception(type(error), error, error.__traceback__))) + "\n"


def write_log(path, text):
    """Ghi nối vào cuối file. False nếu không ghi được."""
    try:
        old = b""
        if os.path.exists(path):
            with open(path, "rb") as file:
                old = file.read()[-MAX_LOG_SIZE:]
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as file:
            file.write((old + text.encode("utf-8", "replace"))[-MAX_LOG_SIZE:])
        return True
    except OSError:
        return False


def show_message(text):
    """Hộp thông báo của Windows. Máy khác, hoặc khi chạy thử không màn hình, thì in ra."""
    if sys.platform == "win32" and os.environ.get("SDL_VIDEODRIVER") != "dummy":
        import ctypes
        error_icon, on_top = 0x10, 0x40000 | 0x10000
        ctypes.windll.user32.MessageBoxW(None, text, "Bang Bang 2D gặp lỗi", error_icon | on_top)
    elif sys.stderr:
        print(text, file=sys.stderr)


def report(error, path, details=""):
    text = describe(error, details)
    if sys.stderr: # Bản .exe không có cửa sổ lệnh
        print(text, file=sys.stderr)
    if write_log(path, text):
        show_message(f"Xin lỗi, game gặp lỗi và phải đóng lại.\n\nThông tin lỗi đã được ghi vào file:\n{path}\n\nBạn gửi file này cho tác giả để sửa giúp nhé.")
    else:
        show_message(f"Xin lỗi, game gặp lỗi và phải đóng lại.\n\nBạn chụp lại thông báo này gửi cho tác giả giúp nhé:\n\n{text[-1200:]}")
