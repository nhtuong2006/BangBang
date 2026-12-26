import math
import pygame
from settings import *
from assets import shared_sprite
from game_clock import game_clock
from ui import blit_center, get_icon, smooth_image, SCALE

# Loại vật phẩm: (màu huy hiệu, icon)
BADGES = {
    "HP": ((62, 186, 84), "cross"),
    "MP": ((48, 140, 246), "bolt"),
    "STAR": ((250, 178, 38), "star"),
}
BADGE_SIZE = 36
DIMMED_ALPHA = 80


class Item:
    def __init__(self, x, y, item_type):
        self.x = x
        self.y = y
        self.item_type = item_type # Nhận 3 giá trị: "HP", "MP", "STAR"
        self.size = 24 # Vùng nhặt, hình vẽ to hơn một chút

        # Ghi nhận thời gian lúc item vừa rơi ra
        self.spawn_time = game_clock.get_ticks()
        self.lifespan = ITEM_LIFESPAN # Item tồn tại 10 giây (10000ms) trước khi biến mất

    def get_color(self):
        return BADGES[self.item_type][0]

    def is_dimmed(self):
        """Đang ở nhịp mờ của lúc nhấp nháy: chỉ xảy ra khi sắp biến mất, càng về cuối càng nhanh."""
        remaining = self.spawn_time + self.lifespan - game_clock.get_ticks()
        if remaining > ITEM_BLINK_TIME:
            return False
        interval = 110 if remaining < ITEM_BLINK_TIME / 3 else 220
        return remaining // interval % 2 == 1

    def get_bob(self):
        """Độ nhấp nhô hiện tại (pixel). Lệch nhịp theo vị trí để các món cạnh nhau không nhún cùng lúc."""
        return math.sin(game_clock.get_ticks() / 280 + self.x * 0.05) * ITEM_BOB_HEIGHT

    def draw(self, surface, offset_x, offset_y):
        draw_x = self.x - offset_x
        draw_y = self.y - offset_y
        alpha = DIMMED_ALPHA if self.is_dimmed() else 255
        for image, y in [(get_ground_shadow(), draw_y + 21), (get_badge(self.item_type), draw_y + self.get_bob())]:
            image.set_alpha(alpha)
            blit_center(surface, image, (draw_x, y))


def get_badge(item_type):
    """Huy hiệu tròn: viền tối, vành sáng, lòng màu sáng dần lên phía trên và icon trắng."""
    color, icon = BADGES[item_type]

    def paint(big):
        center, radius = (big.get_width() // 2,) * 2, big.get_width() // 2
        light = [min(255, c + 70) for c in color]
        pygame.draw.circle(big, (20, 28, 22), center, radius)
        pygame.draw.circle(big, light, center, radius - 2 * SCALE)
        inner = radius - 4 * SCALE
        steps = 12
        for i in range(steps): # Vòng nhỏ dần và lệch lên trên, sáng dần
            mix = i / steps * 0.45
            shade = [int(c + (l - c) * mix) for c, l in zip(color, light)]
            shift = int(inner * 0.35 * i / steps)
            pygame.draw.circle(big, shade, (center[0], center[1] - shift), inner - int(inner * 0.6 * i / steps))

    def create():
        badge = smooth_image((BADGE_SIZE, BADGE_SIZE), (20, 28, 22), paint)
        middle = BADGE_SIZE // 2
        dark = tuple(c // 2 for c in color)
        blit_center(badge, get_icon(icon, 20, dark), (middle, middle + 1)) # Bóng của icon
        blit_center(badge, get_icon(icon, 20, WHITE), (middle, middle))
        return badge
    return shared_sprite(("badge", item_type), create)


def get_ground_shadow():
    def paint(big):
        pygame.draw.ellipse(big, (0, 0, 0, 90), big.get_rect())
    return shared_sprite("item shadow", lambda: smooth_image((26, 9), BLACK, paint))


def prepare():
    get_ground_shadow()
    for item_type in BADGES:
        get_badge(item_type)
