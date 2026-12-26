"""Gợi ý trong trận cho ván đầu tiên. Làm xong bước nào thì bước đó ẩn đi, xong hết thì địch mới ra.

Chỉ theo dõi người chơi đã làm gì, không đổi gì trong trận; Game giữ địch lại trong lúc này. Chữ và hình lấy từ guide.py.
"""
import math
import pygame
from settings import *
from assets import load_image, shared_sprite
from game_clock import game_clock
from guide import BUSH_TEXT, CONTROLS, LIGHT, draw_control, draw_lines
from ui import GOLD, HP_COLOR, PANEL_BORDER, PANEL_COLOR, blit_center, get_outlined_text, get_text, rounded_box

LEFT, TOP, PANEL_WIDTH, GAP = 12, 64, 388, 8
MOVE_DISTANCE = 120             # Đi được chừng này thì coi như đã biết di chuyển
DONE_TIME = 700                 # Ô vừa xong còn hiện viền xanh bấy lâu rồi mới ẩn
SKIP_TEXT = "ENTER: bỏ qua phần tập lái"

# Bước -> (tiêu đề, các dòng của CONTROLS trong guide.py, chiều cao ô)
STEPS = {
    "move": ("Di chuyển thử", CONTROLS[0:1], 70),
    "shoot": ("Ngắm rồi bắn thử", CONTROLS[1:3], 104),
    "skill": ("Dùng thử một kỹ năng", CONTROLS[3:4], 70),
    "bush": ("Nấp vào bụi cỏ", (), 84),
}


class Tutorial:
    def __init__(self, player, has_bushes=True):
        self.waiting = [name for name in STEPS if has_bushes or name != "bush"]
        self.done_at = {}           # Bước đã xong -> lúc xong
        self._place = (player.x, player.y)
        self._walked = 0

    def update(self, player, has_fired):
        """Gọi mỗi bước của trận, sau khi xe đã thực hiện lệnh. Trả về các bước vừa xong."""
        place = (player.x, player.y)
        self._walked += math.dist(place, self._place)
        self._place = place
        passed = {"move": self._walked >= MOVE_DISTANCE, "shoot": has_fired, "skill": bool(player.used), "bush": player.is_hidden}
        finished = [name for name in self.waiting if passed[name]]
        for name in finished:
            self.waiting.remove(name)
            self.done_at[name] = game_clock.get_ticks()
        return finished

    @property
    def is_finished(self):
        return not self.waiting

    def get_panels(self):
        """Các khung cho Hud: (tên, vùng trên màn hình, hàm vẽ). Mỗi bước có chỗ cố định nên không bị xô dịch."""
        panels, y = [], TOP
        for name, (_, _, height) in STEPS.items():
            is_done = name in self.done_at
            if name in self.waiting or (is_done and game_clock.get_ticks() - self.done_at[name] < DONE_TIME):
                panels.append(("tutorial " + name, pygame.Rect(LEFT, y, PANEL_WIDTH, height),
                               lambda surface, rect, name=name, is_done=is_done: surface.blit(get_step_image(name, is_done), rect)))
            y += height + GAP
        if self.waiting:
            image = get_outlined_text(SKIP_TEXT, 14, LIGHT)
            panels.append(("tutorial skip", image.get_rect(topleft=(LEFT + 4, y)), lambda surface, rect: surface.blit(image, rect)))
        return panels


def get_step_image(name, is_done):
    def create():
        title, rows, height = STEPS[name]
        image = rounded_box((PANEL_WIDTH, height), 11, PANEL_COLOR, (*HP_COLOR, 255) if is_done else PANEL_BORDER, 3 if is_done else 1).copy()
        left = 14
        if name == "bush":
            bush = load_image("bush1.png", (120, 120))
            if bush:
                blit_center(image, bush, (46, height // 2))
            left = 90
            draw_lines(image, BUSH_TEXT, 15, LIGHT, left, 34, PANEL_WIDTH - left - 12)
        image.blit(get_text(title, 15, HP_COLOR if is_done else GOLD), (left, 9))
        for i, (keys, text) in enumerate(rows):
            draw_control(image, keys, text, left, 34 + 33 * i)
        return image
    return shared_sprite(("tutorial", name, is_done), create)


def prepare():
    for name in STEPS:
        for is_done in (False, True):
            get_step_image(name, is_done)


def find_nearest_bush(player, bushes):
    return min(bushes, key=lambda bush: math.dist(bush.rect.center, (player.x, player.y)), default=None)
