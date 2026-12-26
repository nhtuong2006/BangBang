"""Màn hướng dẫn: hai trang, dùng hình có sẵn trong game. Kỹ năng đọc từ TANKS, con số đọc từ settings.py.

Gợi ý trong ván đầu (tutorial.py) và bảng khi thua (menu.py) cũng lấy chữ và hình ở đây.
"""
import math
import pygame
from settings import *
from assets import load_image, shared_sprite
from enemy import BossEnemy, EnemyTank, KamikazeEnemy, SniperEnemy
from item import get_badge
from tank_cards import KEY_NAMES, wrap_text
from tanks import TANK_TYPES
from ui import (GOLD, PANEL_COLOR, TITLE_GOLD, TITLE_WHITE, blit_center, get_icon, get_text, get_title, rounded_box)
from widgets import CENTER, DARK_BUTTON, GREEN_BUTTON, Button

LIGHT, SOFT = (232, 238, 232), (190, 204, 190)
LEFT = pygame.Rect(40, 112, 440, 316)
RIGHT = pygame.Rect(500, 112, 484, 316)
BOTTOM_LEFT = pygame.Rect(40, 444, 440, 196)
BOTTOM_RIGHT = pygame.Rect(500, 444, 484, 196)

CONTROLS = [(("W", "A", "S", "D"), "Di chuyển (hoặc phím mũi tên)"), (("Chuột",), "Ngắm"), (("Chuột trái",), "Bắn, giữ để bắn liên tục"),
            (("SPACE", "E", "Q", "Chuột phải"), "Kỹ năng"), (("ESC",), "Tạm dừng"), (("F11", "M"), "Toàn màn hình, tắt tiếng")]
ITEMS = [("HP", f"+{ITEM_HP_RESTORE} máu"), ("MP", f"+{ITEM_MP_RESTORE} năng lượng"), ("STAR", f"Bất tử {INVINCIBLE_DURATION // 1000} giây")]

BUSH_TEXT = "Đứng giữa bụi thì địch mất dấu bạn."


def seconds(ms):
    return f"{ms / 1000:g}".replace(".", ",")


# (lớp địch, cỡ hình, tên, nó làm gì, cách đối phó)
ENEMIES = [
    (EnemyTank, 124, "Tank thường", "Thấy bạn là đuổi theo, vừa bắn vừa đi ngang.", "Nấp sau tường, ló ra bắn rồi nấp lại."),
    (SniperEnemy, 124, "Sniper", f"Tia đỏ hiện {seconds(SNIPER_AIM_TIME)} giây rồi bắn viên đạn rất nhanh.", "Thấy tia đỏ thì đi ngang ngay hoặc nấp sau tường."),
    (KamikazeEnemy, 164, "Kamikaze", "Không bắn, lao thẳng vào bạn rồi tự nổ.", "Ưu tiên bắn hạ từ xa. Tiếng bíp càng dồn là nó càng gần."),
    (BossEnemy, 184, "Boss đợt cuối", f"{BOSS_MAX_HP} máu, bắn chùm và bắn vòng tròn. Dưới {BOSS_RAGE_HP_RATIO:.0%} máu thì đánh nhanh hơn và gọi Kamikaze.",
     "Vùng đỏ trên đất báo trước hướng đạn. Giữ khoảng cách và lách qua khe giữa các viên."),
]


def get_enemy(kind):
    """Mục của một loại địch trong ENEMIES."""
    return next(entry for entry in ENEMIES if entry[0].KIND == kind)


class Guide:
    """Một bảng của overlays.py: có buttons, hover, handle_key và draw."""

    COVERS = True   # Thay hẳn cho màn hình phía dưới

    def __init__(self, tank, close, click, practice):
        self.kind = TANK_TYPES[tank]
        self.close, self.click, self.practice = close, click, practice
        self.page = 0
        self.pages = [Button("Điều khiển", "←", (CENTER - 327, 700), (194, 50), DARK_BUTTON, lambda: self.turn(0), lambda: self.page == 0),
                      Button("Kẻ địch", "→", (CENTER - 119, 700), (194, 50), DARK_BUTTON, lambda: self.turn(1), lambda: self.page == 1)]
        self.buttons = self.pages + [Button("Tập lái", "T", (CENTER + 89, 700), (194, 50), DARK_BUTTON, practice),
                                     Button("Đã hiểu", "ESC", (CENTER + 312, 700), (224, 50), GREEN_BUTTON, close)]

    def turn(self, page):
        self.page = page
        self.click()

    def hover(self, button):
        pass

    def handle_key(self, key):
        if key in (pygame.K_LEFT, pygame.K_RIGHT):
            self.turn(0 if key == pygame.K_LEFT else 1)
        elif key in (pygame.K_ESCAPE, pygame.K_h, pygame.K_RETURN, pygame.K_KP_ENTER):
            self.close()
        elif key == pygame.K_t:
            self.practice()

    def draw(self, screen):
        screen.blit(get_page(self.page, self.kind), (0, 0))


def get_page(page, kind):
    build = build_enemy_page if page else lambda: build_control_page(kind)
    return shared_sprite(("guide", page, None if page else kind.id), build)


# ----------------------------------------------------------------------
# Dựng sẵn mỗi trang một lần
# ----------------------------------------------------------------------
def new_page(title):
    page = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    page.fill((6, 12, 8, 120))
    blit_center(page, get_title(title, 46, TITLE_GOLD), (CENTER, 62))
    return page


def draw_panel(page, rect, title, color=LIGHT):
    page.blit(rounded_box(rect.size, 14, (*PANEL_COLOR[:3], 235), (130, 150, 132, 180), 1), rect)
    page.blit(get_text(title, 19, color), (rect.x + 18, rect.y + 13))


def draw_lines(page, text, size, color, x, y, width):
    """Vẽ một câu tự xuống dòng, trả về y của dòng kế tiếp."""
    for line in wrap_text(text, size, width):
        page.blit(get_text(line, size, color, bold=False), (x, y))
        y += size + 5
    return y


def draw_key(page, name, x, y):
    """Ô phím, trả về x ngay sau ô."""
    text = get_text(name, 13, WHITE)
    chip = rounded_box((max(28, text.get_width() + 16), 26), 6, (54, 68, 58, 255), (170, 186, 170, 255), 1)
    page.blit(chip, (x, y))
    blit_center(page, text, (x + chip.get_width() / 2, y + 13))
    return x + chip.get_width() + 5


def draw_control(page, keys, text, x, y, text_x=0):
    """Một dòng: các ô phím rồi tới công dụng. text_x: chữ bắt đầu từ đây để các dòng thẳng cột."""
    for name in keys:
        x = draw_key(page, name, x, y)
    page.blit(get_text(text, 15, LIGHT, bold=False), (max(x + 8, text_x), y + 3))


def build_control_page(kind):
    page = new_page("HƯỚNG DẪN")
    draw_panel(page, LEFT, "Phím điều khiển", GOLD)
    y = LEFT.y + 50
    for keys, text in CONTROLS:
        draw_control(page, keys, text, LEFT.x + 18, y, LEFT.x + 150)
        y += 43

    draw_panel(page, RIGHT, f"Kỹ năng của {kind.name}", GOLD)
    y = RIGHT.y + 50
    for skill in kind.skills:
        box = pygame.Rect(RIGHT.x + 18, y, 50, 50)
        page.blit(rounded_box(box.size, 9, (12, 20, 15, 235), (*skill.color, 220), 1), box)
        blit_center(page, get_icon(skill.icon, 28, skill.color), box.center)
        name = get_text(skill.label, 15, skill.color)
        page.blit(name, (box.right + 14, y - 1))
        key = get_text(KEY_NAMES[skill.slot], 13, SOFT)
        page.blit(key, (box.right + 24 + name.get_width(), y + 1))
        draw_lines(page, skill.text, 14, LIGHT, box.right + 14, y + 19, RIGHT.width - 100)
        y += 64

    draw_panel(page, BOTTOM_LEFT, "Bụi cỏ", GOLD)
    bush = load_image("bush1.png", (190, 190))
    if bush:
        blit_center(page, bush, (BOTTOM_LEFT.x + 86, BOTTOM_LEFT.y + 112))
    x, width = BOTTOM_LEFT.x + 176, BOTTOM_LEFT.width - 192
    y = draw_lines(page, BUSH_TEXT, 15, LIGHT, x, BOTTOM_LEFT.y + 52, width) + 6
    draw_lines(page, f"Bắn là lộ trong {seconds(REVEAL_DURATION)} giây, địch tới sát cũng thấy bạn. Địch cũng nấp được như vậy.", 15, SOFT, x, y, width)

    draw_panel(page, BOTTOM_RIGHT, "Vật phẩm rơi ra khi hạ địch", GOLD)
    for i, (item, text) in enumerate(ITEMS):
        x = BOTTOM_RIGHT.x + BOTTOM_RIGHT.width * (2 * i + 1) // 6
        badge = get_badge(item)
        big = pygame.transform.smoothscale(badge, (badge.get_width() * 3 // 2, badge.get_height() * 3 // 2))
        blit_center(page, big, (x, BOTTOM_RIGHT.y + 82))
        blit_center(page, get_text(text, 15, LIGHT), (x, BOTTOM_RIGHT.y + 126))
    blit_center(page, get_text(f"Nhặt trong {seconds(ITEM_LIFESPAN)} giây, nhấp nháy là sắp biến mất.", 14, SOFT, bold=False), (BOTTOM_RIGHT.centerx, BOTTOM_RIGHT.y + 164))
    return page


def build_enemy_page():
    page = new_page("KẺ ĐỊCH")
    for i, (enemy_class, size, name, habit, answer) in enumerate(ENEMIES):
        rect = pygame.Rect(40 + i % 2 * 480, 112 + i // 2 * 268, 464, 254)
        page.blit(rounded_box(rect.size, 14, (*PANEL_COLOR[:3], 235), (130, 150, 132, 180), 1), rect)
        blit_center(page, draw_enemy(enemy_class, size), (rect.x + 84, rect.centery))
        x, width = rect.x + 170, rect.width - 186
        page.blit(get_title(name, 22, TITLE_WHITE), (x - 3, rect.y + 20))
        y = draw_lines(page, habit, 15, LIGHT, x, rect.y + 62, width) + 10
        page.blit(get_text("Cách đối phó", 15, GOLD), (x, y))
        draw_lines(page, answer, 15, LIGHT, x, y + 23, width)
    return page


def draw_enemy(enemy_class, size):
    """Hình xe địch, dựng thẳng ở cỡ cần dùng cho nét."""
    enemy = type("Picture", (enemy_class,), {"SIZE": size})(0, 0)
    side = enemy.size * 2
    image = pygame.Surface((side, side), pygame.SRCALPHA)
    enemy.angle_rad = math.radians(-68)
    enemy.draw_shadow(image, -side // 2, -side // 2)
    enemy.draw_body(image, side // 2, side // 2)
    if enemy.TURRET_IMAGE:
        enemy.draw_turret(image, side // 2, side // 2)
    return image
