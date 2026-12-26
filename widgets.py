"""Nút bấm và thanh kéo dùng chung cho mọi màn hình ngoài trận."""
import pygame
from settings import *
from assets import shared_sprite
from ui import DISABLED_COLOR, GOLD, SCALE, blit_center, get_icon, get_text, rounded_box, smooth_image

GREEN_BUTTON = (52, 142, 66)
RED_BUTTON = (142, 58, 50)
DARK_BUTTON = (44, 56, 52)
CENTER = WIDTH // 2


class Button:
    def __init__(self, label, key, center, size, color, action, is_selected=None, is_locked=None):
        self.label = label
        self.key = key              # Tên phím tắt ghi trên nút, có thể để trống
        self.rect = pygame.Rect((0, 0), size)
        self.rect.center = center
        self.color = color
        self.action = action
        self.is_selected = is_selected or (lambda: False)
        self.is_locked = is_locked or (lambda: False) # Khóa thì nút xám và có ổ khóa thay cho phím tắt

    def draw(self, screen, hovered, pressed):
        label = self.label() if callable(self.label) else self.label
        image = get_button_image(label, self.key, self.rect.size, self.color, hovered, self.is_selected(), self.is_locked())
        screen.blit(image, self.rect.move(0, 2 if pressed else 0))


class Slider:
    """Thanh kéo từ 0% tới 100%."""

    def __init__(self, label, center_y, get_value, set_value):
        self.label = label
        self.track = pygame.Rect(CENTER - 60, center_y - 4, 180, 8)
        self.area = self.track.inflate(24, 22) # Vùng bấm rộng hơn hình vẽ cho dễ trúng
        self.get_value = get_value
        self.set_value = set_value

    def drag(self, x):
        self.set_value(max(0.0, min(1.0, (x - self.track.x) / (self.track.width - 1))))

    def draw(self, screen, active, muted):
        value = self.get_value()
        color = DISABLED_COLOR if muted else GOLD
        label = get_text(self.label, 17, (222, 230, 220), bold=False)
        screen.blit(label, label.get_rect(midright=(self.track.x - 18, self.track.centery)))
        screen.blit(rounded_box(self.track.size, 4, (6, 10, 8, 230), (150, 170, 150, 120), 1), self.track)
        filled = round(self.track.width * value)
        if filled >= 8:
            screen.blit(rounded_box((filled, 8), 4, color), self.track)
        knob = rounded_box((22, 22) if active else (18, 18), 11 if active else 9, WHITE if active else (226, 232, 226), (20, 28, 22))
        blit_center(screen, knob, (self.track.x + filled, self.track.centery))
        number = get_text(f"{round(value * 100)}%", 15, color)
        screen.blit(number, number.get_rect(midleft=(self.track.right + 18, self.track.centery)))


def _lighter(color, amount):
    return tuple(min(255, c + amount) for c in color)


def get_button_image(label, key, size, color, hovered, selected, locked=False):
    def create():
        base = _lighter(color, 26) if hovered else color
        border = GOLD if selected else _lighter(base, 60)
        width, height = size

        def paint(big):
            rect, radius, edge = big.get_rect(), 13 * SCALE, (3 if selected else 2) * SCALE
            pygame.draw.rect(big, border, rect, border_radius=radius)
            inside = rect.inflate(-2 * edge, -2 * edge)
            pygame.draw.rect(big, _lighter(base, -18 if min(base) > 18 else 0), inside, border_radius=radius - edge)
            inside.height = inside.height * 11 // 20 # Nửa trên sáng hơn cho nút có khối
            pygame.draw.rect(big, base, inside, border_top_left_radius=radius - edge, border_top_right_radius=radius - edge)

        image = smooth_image(size, border, paint)
        middle = width // 2
        if locked:
            blit_center(image, get_icon("lock", 22, DISABLED_COLOR), (width - 30, height // 2))
        elif key:
            key_text = get_text(key, 12, (226, 232, 226))
            chip = rounded_box((max(24, key_text.get_width() + 14), 22), 6, (0, 0, 0, 110))
            chip_rect = chip.get_rect(midright=(width - 12, height // 2))
            image.blit(chip, chip_rect)
            blit_center(image, key_text, chip_rect.center)
            if width <= 200: # Nút hẹp thì canh chữ vào giữa phần còn trống bên trái ô phím
                middle = (chip_rect.left + 8) // 2
        text_size = 24 if height > 50 else 20
        blit_center(image, get_text(label, text_size, (0, 0, 0)), (middle + 1, height // 2 + 1))
        blit_center(image, get_text(label, text_size, GOLD if selected else DISABLED_COLOR if locked else WHITE), (middle, height // 2 - 1))
        return image
    return shared_sprite(("button", label, key, size, color, hovered, selected, locked), create)
