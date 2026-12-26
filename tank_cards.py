"""Màn chọn tank: thẻ của từng tank và ô giải thích kỹ năng. Mọi nội dung đọc từ TANKS trong settings.py."""
import pygame
from settings import *
from assets import shared_sprite
from tank import Tank
from tanks import TANK_TYPES
from ui import (GOLD, PANEL_COLOR, blit_center, get_icon, get_text, get_title, rounded_box, TITLE_GOLD, TITLE_WHITE)

CARDS_TOP, CARD_HEIGHT = 134, 462
CARD_MARGIN, CARD_GAP = 26, 14
PICTURE_SIZE = 116              # Thân xe trên thẻ, to hơn trong trận
SKILL_SLOT, SKILL_GAP = 48, 4
SKILL_ROW = 396                 # Mép trên của hàng kỹ năng, tính từ mép trên của thẻ
TIP_WIDTH = 300
SOFT_TEXT = (206, 216, 206)

# (nhãn, cách lấy giá trị, cách ghi). Thanh dài bao nhiêu là so với tank cao nhất ở chỉ số đó
STATS = [("Máu", lambda kind: kind.hp, "{:.0f}"), ("Tốc độ", lambda kind: kind.speed, "{:.1f}"),
         ("Sát thương", lambda kind: kind.damage, "{:.0f}"), ("Tốc độ bắn", lambda kind: 1000 / kind.cooldown, "{:.1f}/giây")]


class TankPicture(Tank):
    SIZE = PICTURE_SIZE


class TankCard:
    """Dùng như một nút bấm của Menu: có label, rect, action và draw."""

    def __init__(self, kind, number, rect, action, is_selected):
        self.kind, self.label, self.number = kind, kind.name, number
        self.rect = rect
        self.action, self.is_selected = action, is_selected
        count = len(kind.skills)
        side = min(SKILL_SLOT, (rect.width - 20 - SKILL_GAP * (count - 1)) // count)
        row = pygame.Rect(0, rect.y + SKILL_ROW, count * (side + SKILL_GAP) - SKILL_GAP, side)
        row.centerx = rect.centerx
        self.skill_rects = [pygame.Rect(row.x + i * (side + SKILL_GAP), row.y, side, side) for i in range(count)]

    def draw(self, screen, hovered, pressed):
        screen.blit(self.get_image(hovered, self.is_selected()), self.rect.move(0, 2 if pressed else 0))

    def find_skill(self, position):
        """(kỹ năng, ô của nó) mà chuột đang chỉ vào, không có thì None."""
        return next(((skill, rect) for skill, rect in zip(self.kind.skills, self.skill_rects) if rect.collidepoint(position)), None)

    def get_image(self, hovered, selected):
        key = ("tank card", self.kind.id, self.number, self.rect.size, hovered, selected)
        return shared_sprite(key, lambda: self.build(hovered, selected))

    def build(self, hovered, selected):
        kind, (width, height) = self.kind, self.rect.size
        middle = width // 2
        color = (46, 58, 44, 242) if selected else (34, 44, 38, 235) if hovered else (*PANEL_COLOR[:3], 225)
        border = GOLD if selected else (190, 206, 190, 220) if hovered else (120, 138, 122, 170)
        image = rounded_box(self.rect.size, 16, color, border, 3 if selected else 2).copy()
        chip = rounded_box((24, 22), 6, (0, 0, 0, 130))
        image.blit(chip, (12, 13))
        blit_center(image, get_text(str(self.number), 13, GOLD if selected else SOFT_TEXT), (24, 24))
        blit_center(image, get_title(kind.name, 24, TITLE_GOLD if selected else TITLE_WHITE), (middle + 8, 26))

        level = get_text(kind.level, 13, (16, 22, 18))
        badge = rounded_box((level.get_width() + 18, 20), 9, TANK_LEVELS[kind.level])
        blit_center(image, badge, (middle, 54))
        blit_center(image, level, (middle, 54))

        tank = TankPicture(0, 0, kind.id)
        tank.angle_rad = -0.9
        spot = (-middle, -130)
        tank.draw_shadow(image, *spot)
        tank.draw(image, *spot)

        lines = wrap_text(kind.description, 14, width - 24)
        for i, line in enumerate(lines):
            blit_center(image, get_text(line, 14, SOFT_TEXT, bold=False), (middle, 212 + 18 * i))
        for i, (label, get_value, form) in enumerate(STATS):
            y = 272 + 31 * i
            value, best = get_value(kind), max(map(get_value, TANK_TYPES.values()))
            image.blit(get_text(label, 13, SOFT_TEXT, bold=False), (16, y - 11))
            number = get_text(form.format(value).replace(".", ","), 13, WHITE)
            image.blit(number, number.get_rect(topright=(width - 16, y - 11)))
            bar = pygame.Rect(16, y + 7, width - 32, 7)
            image.blit(rounded_box(bar.size, 3, (6, 10, 8, 230)), bar)
            image.blit(rounded_box((max(8, round(bar.width * value / best)), 7), 3, GOLD if selected else (150, 190, 140)), bar)
        for skill, rect in zip(kind.skills, self.skill_rects):
            rect = rect.move(-self.rect.x, -self.rect.y)
            image.blit(rounded_box(rect.size, 9, (12, 20, 15, 235), (*skill.color, 200), 1), rect)
            blit_center(image, get_icon(skill.icon, round(rect.width * 0.54), skill.color), rect.center)
        return image


def build_cards(choose, get_chosen):
    """Một thẻ cho mỗi tank, chia đều chiều ngang màn hình."""
    count = len(TANK_TYPES)
    width = min(232, (WIDTH - 2 * CARD_MARGIN - CARD_GAP * (count - 1)) // count)
    left = (WIDTH - count * width - CARD_GAP * (count - 1)) // 2
    return [TankCard(kind, i + 1, pygame.Rect(left + i * (width + CARD_GAP), CARDS_TOP, width, CARD_HEIGHT),
                     lambda name=name: choose(name), lambda name=name: get_chosen() == name)
            for i, (name, kind) in enumerate(TANK_TYPES.items())]


def wrap_text(text, size, width):
    """Ngắt câu thành các dòng không rộng quá width."""
    lines = [""]
    for word in text.split():
        longer = f"{lines[-1]} {word}".strip()
        if lines[-1] and get_text(longer, size, SOFT_TEXT, False).get_width() > width:
            lines.append(word)
        else:
            lines[-1] = longer
    return lines


def get_tip(skill):
    """Ô giải thích một kỹ năng: tên, phím, tác dụng, năng lượng và hồi chiêu."""
    def create():
        lines = wrap_text(skill.text, 15, TIP_WIDTH - 32)
        image = rounded_box((TIP_WIDTH, 78 + 20 * len(lines)), 12, (10, 16, 12, 248), (*skill.color, 255), 2).copy()
        image.blit(get_text(skill.label, 17, skill.color), (16, 11))
        key = get_text(KEY_NAMES[skill.slot], 13, WHITE)
        chip = rounded_box((key.get_width() + 16, 22), 6, (255, 255, 255, 40))
        place = chip.get_rect(topright=(TIP_WIDTH - 14, 11))
        image.blit(chip, place)
        blit_center(image, key, place.center)
        for i, line in enumerate(lines):
            image.blit(get_text(line, 15, (232, 238, 232), False), (16, 40 + 20 * i))
        cost = f"{skill.cost} năng lượng   •   hồi chiêu {skill.cooldown / 1000:g} giây".replace(".", ",")
        image.blit(get_text(cost, 13, (150, 196, 255), False), (16, 48 + 20 * len(lines)))
        return image
    return shared_sprite(("skill tip", skill), create)


KEY_NAMES = {"SPACE": "SPACE", "E": "E", "Q": "Q", "RMB": "Chuột phải"}


def draw_tip(screen, skill, rect):
    """Vẽ ô giải thích ngay trên ô kỹ năng, không lọt ra ngoài màn hình."""
    image = get_tip(skill)
    place = image.get_rect(midbottom=(rect.centerx, rect.top - 8))
    screen.blit(image, place.clamp(screen.get_rect().inflate(-12, -12)))
