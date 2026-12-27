"""Thẻ nâng cấp ở màn chọn giữa hai đợt, và hàng biểu tượng các nâng cấp đã chọn."""
import pygame
from settings import *
from assets import shared_sprite
from tank_cards import wrap_text
from ui import (GOLD, PANEL_COLOR, TITLE_WHITE, blit_center, get_icon, get_outlined_text, get_text, get_title, rounded_box)
from upgrades import UPGRADE_TYPES

CARD_SIZE, CARD_GAP, CARDS_Y = (236, 316), 26, 396
SOFT_TEXT = (214, 224, 214)
CHIP_SIZE, CHIP_GAP = 46, 8


class UpgradeCard:
    """Dùng như một nút bấm của Menu: có label, rect, action và draw."""

    def __init__(self, kind, number, rect, get_count, action):
        self.kind, self.label, self.number, self.rect = kind, kind.name, number, rect
        self.get_count, self.action = get_count, action

    def draw(self, screen, hovered, pressed):
        count = self.get_count()
        key = ("upgrade card", self.kind.id, self.number, count, hovered)
        screen.blit(shared_sprite(key, lambda: self.build(count, hovered)), self.rect.move(0, 2 if pressed else 0))

    def build(self, count, hovered):
        kind, (width, height) = self.kind, self.rect.size
        middle = width // 2
        image = rounded_box(self.rect.size, 18, (40, 52, 46, 250) if hovered else (*PANEL_COLOR[:3], 240), kind.color, 5 if hovered else 3).copy()
        tier = get_text(kind.tier.upper(), 13, (16, 22, 18))
        blit_center(image, rounded_box((tier.get_width() + 22, 24), 11, kind.color), (middle, 30))
        blit_center(image, tier, (middle, 30))
        blit_center(image, rounded_box((92, 92), 46, (0, 0, 0, 120), kind.color, 2), (middle, 100))
        blit_center(image, get_icon(kind.icon, 50, kind.color), (middle, 100))
        blit_center(image, get_title(kind.name, 23, TITLE_WHITE), (middle, 172))
        for i, line in enumerate(wrap_text(kind.text, 15, width - 32)):
            blit_center(image, get_text(line, 15, SOFT_TEXT, bold=False), (middle, 204 + 20 * i))
        for i in range(kind.limit): # Chấm đầy là đã có, chấm viền sáng là lần sắp chọn
            spot = (middle + (i - (kind.limit - 1) / 2) * 20, 262)
            pygame.draw.circle(image, kind.color if i <= count else (110, 122, 114), spot, 7)
            if i >= count:
                pygame.draw.circle(image, (20, 28, 24), spot, 5)
        blit_center(image, rounded_box((34, 24), 7, (255, 255, 255, 40)), (middle, height - 26))
        blit_center(image, get_text(str(self.number), 15, WHITE), (middle, height - 26))
        return image


def build_upgrade_cards(kinds, get_count, choose):
    """Các thẻ xếp ngang giữa màn hình."""
    width, height = CARD_SIZE
    left = (WIDTH - len(kinds) * (width + CARD_GAP) + CARD_GAP) // 2
    return [UpgradeCard(kind, i + 1, pygame.Rect(left + i * (width + CARD_GAP), CARDS_Y - height // 2, width, height),
                        lambda kind=kind: get_count(kind), lambda i=i: choose(i)) for i, kind in enumerate(kinds)]


def get_chips(owned, center_y):
    """(nâng cấp, số lần, ô vuông) của những thứ đã chọn, xếp ngang giữa màn hình."""
    chosen = [(kind, owned[kind.id]) for kind in UPGRADE_TYPES.values() if owned.get(kind.id)]
    left = (WIDTH - len(chosen) * (CHIP_SIZE + CHIP_GAP) + CHIP_GAP) // 2
    return [(kind, count, pygame.Rect(left + i * (CHIP_SIZE + CHIP_GAP), center_y - CHIP_SIZE // 2, CHIP_SIZE, CHIP_SIZE))
            for i, (kind, count) in enumerate(chosen)]


def draw_owned(screen, owned, center_y, mouse):
    """Hàng biểu tượng các nâng cấp đã chọn kèm số lần. Rê chuột vào thì hiện tên và tác dụng."""
    chips = get_chips(owned, center_y)
    if not chips:
        return
    width = max(260, len(chips) * (CHIP_SIZE + CHIP_GAP) + 28)
    blit_center(screen, rounded_box((width, 92), 14, (*PANEL_COLOR[:3], 225), (150, 170, 150, 150)), (WIDTH // 2, center_y - 9))
    blit_center(screen, get_text("Nâng cấp đã chọn", 14, GOLD), (WIDTH // 2, center_y - 40))
    for kind, count, rect in chips:
        screen.blit(shared_sprite(("upgrade chip", kind.id, count), lambda: build_chip(kind, count)), rect)
    pointed = next((kind for kind, _, rect in chips if rect.collidepoint(mouse)), None)
    if pointed:
        text = get_text(f"{pointed.name}: {pointed.text}", 14, WHITE)
        tip = pygame.Rect(0, 0, text.get_width() + 24, 30)
        tip.midbottom = (mouse[0], center_y - 26)
        tip.clamp_ip(screen.get_rect().inflate(-12, -12))
        screen.blit(rounded_box(tip.size, 9, (10, 16, 12, 250), pointed.color, 1), tip)
        blit_center(screen, text, tip.center)


def build_chip(kind, count):
    image = rounded_box((CHIP_SIZE, CHIP_SIZE), 10, (12, 20, 15, 240), kind.color, 2).copy()
    blit_center(image, get_icon(kind.icon, 24, kind.color), (CHIP_SIZE // 2, CHIP_SIZE // 2 - 4))
    number = get_outlined_text(f"x{count}", 13, WHITE)
    image.blit(number, number.get_rect(bottomright=(CHIP_SIZE - 3, CHIP_SIZE - 1)))
    return image
