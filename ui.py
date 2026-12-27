"""Khối dựng của giao diện: chữ, khung bo góc, thanh máu và icon vẽ bằng code.

Mọi hình đều được vẽ to gấp SCALE lần, thu nhỏ cho mịn rồi cache lại; mỗi khung hình chỉ còn việc dán ảnh.
"""
import math
import pygame
from settings import *
from assets import shared_sprite
from game_clock import game_clock

SCALE = 4
PANEL_COLOR = (16, 22, 20, 205)
PANEL_BORDER = (150, 170, 150, 150)
BAR_BACK = (22, 24, 24, 230)
HP_COLOR = (72, 208, 98)
LOW_HP_COLOR = (255, 236, 230)
ENEMY_HP_COLOR = (232, 78, 68)
MP_COLOR = (62, 156, 255)
GOLD = (255, 216, 92)
TITLE_GOLD = ((255, 240, 150), (244, 150, 36))      # Màu (trên, dưới) của chữ tiêu đề
TITLE_RED = ((255, 150, 126), (206, 42, 36))
TITLE_WHITE = ((255, 255, 255), (178, 200, 190))
WARNING_COLOR = (255, 96, 84)
DISABLED_COLOR = (128, 132, 132)


# ----------------------------------------------------------------------
# Khối dựng cơ bản
# ----------------------------------------------------------------------
def get_font(size, bold=True):
    return shared_sprite(("font", size, bold), lambda: pygame.font.SysFont('tahoma', size, bold=bold))


def get_text(text, size, color, bold=True):
    return shared_sprite(("text", text, size, color, bold), lambda: get_font(size, bold).render(text, True, color))


def get_outlined_text(text, size, color, outline=(12, 18, 14)):
    """Chữ có viền tối, đọc được trên mọi nền."""
    def create():
        letters, dark = get_text(text, size, color), get_text(text, size, outline)
        image = pygame.Surface((letters.get_width() + 4, letters.get_height() + 4), pygame.SRCALPHA)
        for offset in ((0, 2), (4, 2), (2, 0), (2, 4), (1, 1), (3, 1), (1, 3), (3, 3)):
            image.blit(dark, offset)
        image.blit(letters, (2, 2))
        return image
    return shared_sprite(("outlined text", text, size, color), create)


def get_title(text, size, colors):
    """Chữ lớn chuyển màu từ trên xuống, viền tối và bóng đổ."""
    def create():
        top, bottom = colors
        letters = get_text(text, size, WHITE).convert_alpha()
        width, height = letters.get_size()
        gradient = pygame.Surface((width, height), pygame.SRCALPHA)
        for y in range(height):
            mix = max(0.0, min(1.0, (y / height - 0.25) / 0.5))
            pygame.draw.line(gradient, [int(a + (b - a) * mix) for a, b in zip(top, bottom)], (0, y), (width, y))
        letters.blit(gradient, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)

        edge = max(3, size // 18)
        image = pygame.Surface((width + 2 * edge, height + 3 * edge), pygame.SRCALPHA)
        outline = get_text(text, size, (34, 22, 12))
        for i in range(24):
            angle = 2 * math.pi * i / 24
            x, y = edge + math.cos(angle) * edge, edge + math.sin(angle) * edge
            for drop in (0, edge):
                image.blit(outline, (round(x), round(y + drop)))
        image.blit(letters, (edge, edge))
        return image
    return shared_sprite(("title", text, size, colors), create)


def blit_center(surface, image, center):
    surface.blit(image, image.get_rect(center=(round(center[0]), round(center[1]))))


def smooth_image(size, base_color, paint):
    """Ảnh trong suốt do paint(ảnh to gấp SCALE lần) vẽ rồi thu nhỏ.

    base_color là màu của phần trong suốt: đặt giống màu viền thì mép không bị ám đen khi thu nhỏ.
    """
    big = pygame.Surface((size[0] * SCALE, size[1] * SCALE), pygame.SRCALPHA)
    big.fill((*base_color[:3], 0))
    paint(big)
    return pygame.transform.smoothscale(big, size)


def rounded_box(size, radius, color, border=None, border_width=2):
    """Khung chữ nhật bo góc, có thể có viền."""
    def paint(big):
        rect = big.get_rect()
        if border:
            pygame.draw.rect(big, border, rect, border_radius=radius * SCALE)
            rect = rect.inflate(-2 * border_width * SCALE, -2 * border_width * SCALE)
        pygame.draw.rect(big, color, rect, border_radius=max(1, (radius - (border_width if border else 0)) * SCALE))

    key = ("box", size, radius, color, border, border_width)
    return shared_sprite(key, lambda: smooth_image(size, border or color, paint))


def get_hp_color(player):
    """Màu thanh máu của người chơi: sắp hết máu thì nháy giữa xanh và trắng."""
    if player.hp < player.max_hp * LOW_HP_RATIO and game_clock.get_ticks() // 250 % 2:
        return LOW_HP_COLOR
    return HP_COLOR


def draw_bar(surface, center_x, top, width, ratio, color):
    """Thanh máu hoặc năng lượng bo góc. Còn một chút cũng vẫn thấy được một chấm màu."""
    inner = width - 2
    ratio = max(0, min(ratio, 1))
    filled = max(BAR_HEIGHT - 2, round(inner * ratio)) if ratio > 0 else 0

    def paint(big):
        pygame.draw.rect(big, BAR_BACK, big.get_rect(), border_radius=BAR_HEIGHT * SCALE // 2)
        if filled:
            rect = pygame.Rect(SCALE, SCALE, filled * SCALE, (BAR_HEIGHT - 2) * SCALE)
            pygame.draw.rect(big, color, rect, border_radius=rect.height // 2)
            shine = pygame.Rect(rect.x + 2 * SCALE, rect.y + SCALE // 2, rect.width - 4 * SCALE, SCALE)
            if shine.width > 0: # Vệt sáng phía trên cho thanh có khối
                pygame.draw.rect(big, [min(255, c + 60) for c in color], shine, border_radius=SCALE // 2)

    bar = shared_sprite(("bar", width, filled, color), lambda: smooth_image((width, BAR_HEIGHT), BAR_BACK, paint))
    surface.blit(bar, (round(center_x - width / 2), round(top)))


# ----------------------------------------------------------------------
# Icon: tọa độ từ -1 tới 1, tâm ở (0, 0)
# ----------------------------------------------------------------------
def _stroke(points, width, closed=False):
    """Nét vẽ đầu tròn đi qua các điểm."""
    def paint(place, unit, surface, color):
        spots = [place(point) for point in points]
        radius = width * unit / 2
        for a, b in zip(spots, spots[1:] + spots[:1] if closed else spots[1:]):
            length = math.dist(a, b) or 1
            nx, ny = (b[1] - a[1]) / length * radius, (a[0] - b[0]) / length * radius
            pygame.draw.polygon(surface, color, [(a[0] + nx, a[1] + ny), (b[0] + nx, b[1] + ny),
                                                 (b[0] - nx, b[1] - ny), (a[0] - nx, a[1] - ny)])
        for spot in spots:
            pygame.draw.circle(surface, color, spot, radius)
    return paint


def _shape(points):
    def paint(place, unit, surface, color):
        pygame.draw.polygon(surface, color, [place(point) for point in points])
    return paint


def _dot(center, radius):
    def paint(place, unit, surface, color):
        pygame.draw.circle(surface, color, place(center), radius * unit)
    return paint


def _circle(radius, width, steps=40):
    points = [(math.cos(2 * math.pi * i / steps) * radius, math.sin(2 * math.pi * i / steps) * radius) for i in range(steps)]
    return _stroke(points, width, closed=True)


def _star_points():
    points = []
    for i in range(10):
        angle = math.radians(36 * i - 90)
        radius = 0.95 if i % 2 == 0 else 0.42
        points.append((math.cos(angle) * radius, math.sin(angle) * radius))
    return points


_SHIELD_OUTLINE = [(0, -0.9), (0.4, -0.7), (0.75, -0.62), (0.72, 0.05), (0.45, 0.55), (0, 0.9),
                   (-0.45, 0.55), (-0.72, 0.05), (-0.75, -0.62), (-0.4, -0.7)]

ICONS = {
    "dash": [_stroke([(-0.65, -0.65), (0, 0), (-0.65, 0.65)], 0.24), _stroke([(0.1, -0.65), (0.75, 0), (0.1, 0.65)], 0.24)],
    "shield": [_stroke(_SHIELD_OUTLINE, 0.18, closed=True),
               _shape([(0, -0.55), (0, 0.55), (-0.27, 0.32), (-0.42, 0), (-0.43, -0.38)])],
    "spread": [_stroke([(-0.75, 0), (0.7, 0)], 0.17), _stroke([(-0.75, 0), (0.55, -0.62)], 0.17),
               _stroke([(-0.75, 0), (0.55, 0.62)], 0.17), _dot((0.7, 0), 0.2), _dot((0.55, -0.62), 0.2), _dot((0.55, 0.62), 0.2)],
    "homing": [_circle(0.58, 0.15), _dot((0, 0), 0.15), _stroke([(0, -0.9), (0, -0.36)], 0.15), _stroke([(0, 0.9), (0, 0.36)], 0.15),
               _stroke([(-0.9, 0), (-0.36, 0)], 0.15), _stroke([(0.9, 0), (0.36, 0)], 0.15)],
    "dash2": [_stroke([(x, -0.6), (x + 0.5, 0), (x, 0.6)], 0.2) for x in (-0.85, -0.25, 0.35)],
    "ram": [_shape([(0.95, 0), (0.1, -0.8), (0.1, 0.8)]), _stroke([(-0.85, -0.4), (-0.2, -0.4)], 0.18), _stroke([(-0.85, 0.4), (-0.2, 0.4)], 0.18),
            _stroke([(-0.6, 0), (-0.2, 0)], 0.18)],
    "armor": [_stroke(_SHIELD_OUTLINE, 0.18, closed=True), _stroke([(0, -0.5), (0, 0.45)], 0.18), _stroke([(-0.4, -0.12), (0.4, -0.12)], 0.18)],
    "blast": [_shape([(math.cos(math.pi * i / 8) * r, math.sin(math.pi * i / 8) * r) for i in range(16) for r in ((0.98, 0.5)[i % 2],)])],
    "repair": [_stroke([(-0.7, 0.7), (0.15, -0.15)], 0.32), # Cờ lê: cán và ngàm hở
               _stroke([(0.42 + 0.4 * math.cos(math.radians(a)), -0.42 + 0.4 * math.sin(math.radians(a))) for a in range(10, 261, 25)], 0.26)],
    "stealth": [_stroke([(-0.9, 0), (-0.45, -0.42), (0, -0.55), (0.45, -0.42), (0.9, 0), (0.45, 0.42), (0, 0.55), (-0.45, 0.42)], 0.14, closed=True),
                _dot((0, 0), 0.22), _stroke([(-0.7, 0.75), (0.7, -0.75)], 0.17)],
    "rapid": [_stroke([(-0.8, y), (0.3, y)], 0.16) for y in (-0.55, 0, 0.55)] + [_dot((0.68, y), 0.2) for y in (-0.55, 0, 0.55)],
    "mine": [_dot((0, 0), 0.52)] + [_stroke([(math.cos(a) * 0.5, math.sin(a) * 0.5), (math.cos(a) * 0.85, math.sin(a) * 0.85)], 0.2)
                                    for a in (math.pi * i / 4 for i in range(8))],
    "leap": [_stroke([(0.5, -0.6), (-0.1, 0), (0.5, 0.6)], 0.24), _stroke([(-0.1, 0), (-0.1, 0)], 0.24), _stroke([(-0.7, -0.65), (-0.7, 0.65)], 0.2)],
    "trap": [_circle(0.8, 0.14), _circle(0.38, 0.13)] + [_stroke([(math.cos(a) * 0.38, math.sin(a) * 0.38), (math.cos(a) * 0.8, math.sin(a) * 0.8)], 0.12)
                                                         for a in (math.pi * i / 3 for i in range(6))],
    "pierce": [_stroke([(-0.9, 0), (0.6, 0)], 0.18), _shape([(0.98, 0), (0.42, -0.36), (0.42, 0.36)]),
               _stroke([(-0.35, -0.65), (-0.35, -0.28)], 0.17), _stroke([(-0.35, 0.65), (-0.35, 0.28)], 0.17),
               _stroke([(0.12, -0.65), (0.12, -0.28)], 0.17), _stroke([(0.12, 0.65), (0.12, 0.28)], 0.17)],
    "charge": [_dot((0, 0), 0.36), _circle(0.72, 0.12)] + [_dot((math.cos(a) * 0.72, math.sin(a) * 0.72), 0.17) for a in (math.pi * i / 2 + 0.78 for i in range(4))],
    "cross": [_stroke([(0, -0.62), (0, 0.62)], 0.5), _stroke([(-0.62, 0), (0.62, 0)], 0.5)],
    "bolt": [_shape([(0.3, -1), (-0.6, 0.16), (-0.06, 0.16), (-0.3, 1), (0.6, -0.2), (0.06, -0.2)])],
    "star": [_shape(_star_points())],
    "clock": [_circle(0.78, 0.17), _stroke([(0, -0.42), (0, 0), (0.32, 0.2)], 0.17)],
    "drop": [_shape([(0, -0.95), (0.3, -0.4), (0.55, 0.02), (-0.55, 0.02), (-0.3, -0.4)]), _dot((0, 0.3), 0.6)],
    "recharge": [_stroke([(0.72 * math.cos(math.radians(a)), 0.72 * math.sin(math.radians(a))) for a in range(-40, 231, 15)], 0.17), # Tia sét trong mũi tên vòng
                 _shape([(0.95, -0.62), (0.28, -0.42), (0.78, 0.02)]), _shape([(0.14, -0.5), (-0.32, 0.08), (-0.04, 0.08), (-0.14, 0.5), (0.32, -0.1), (0.04, -0.1)])],
    "lock": [_shape([(-0.62, -0.05), (0.62, -0.05), (0.62, 0.85), (-0.62, 0.85)]), # Thân khóa và quai
             _stroke([(-0.38, -0.05), (-0.38, -0.45), (-0.2, -0.78), (0.2, -0.78), (0.38, -0.45), (0.38, -0.05)], 0.2)],
}


def get_icon(name, size, color):
    def paint(big):
        middle = unit = big.get_width() / 2
        for part in ICONS[name]:
            part(lambda point: (middle + point[0] * unit, middle + point[1] * unit), unit, big, color)
    return shared_sprite(("icon", name, size, color), lambda: smooth_image((size, size), color, paint))
