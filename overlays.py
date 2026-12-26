"""Các bảng mở đè lên màn hình đang có, ví dụ bảng hỏi lại, màn hướng dẫn (guide.py). Trạng thái của Game không đổi trong lúc bảng đang mở.

Khi có bảng thì Menu chỉ nhận nút của bảng, và Game chuyển mọi phím (trừ F11, M) cho handle_key().
"""
import pygame
from ui import PANEL_COLOR, TITLE_WHITE, blit_center, get_text, get_title, rounded_box
from settings import *
from widgets import CENTER, DARK_BUTTON, RED_BUTTON, Button

ENTER_KEYS = (pygame.K_RETURN, pygame.K_KP_ENTER)


class Question:
    """Hỏi lại Có/Không trước khi làm việc khó quay lại. Luôn chọn sẵn Không."""
    COVERS = False
    CENTER_Y = 384

    def __init__(self, title, note, action, close):
        self.title, self.note = title, note
        self.action, self.close = action, close
        self.chosen = 1
        self.buttons = [Button("Có", "", (CENTER - 100, self.CENTER_Y + 58), (180, 50), RED_BUTTON, self.accept, lambda: self.chosen == 0),
                        Button("Không", "ESC", (CENTER + 100, self.CENTER_Y + 58), (180, 50), DARK_BUTTON, self.close, lambda: self.chosen == 1)]

    def accept(self):
        self.close()
        self.action()

    def hover(self, button):
        self.chosen = self.buttons.index(button)

    def handle_key(self, key):
        if key == pygame.K_ESCAPE:
            self.close()
        elif key in ENTER_KEYS:
            self.buttons[self.chosen].action()
        elif key in (pygame.K_LEFT, pygame.K_RIGHT):
            self.chosen = 0 if key == pygame.K_LEFT else 1

    def draw(self, screen):
        blit_center(screen, rounded_box((460, 230), 20, (*PANEL_COLOR[:3], 245), (190, 206, 190, 220)), (CENTER, self.CENTER_Y))
        blit_center(screen, get_title(self.title, 36, TITLE_WHITE), (CENTER, self.CENTER_Y - 62))
        blit_center(screen, get_text(self.note, 16, (206, 216, 206), bold=False), (CENTER, self.CENTER_Y - 14))
