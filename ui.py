"""Giao diện: chữ, khung bo góc, thanh máu, icon vẽ bằng code và HUD trong trận.

Mọi hình đều được vẽ to gấp SCALE lần, thu nhỏ cho mịn rồi cache lại; mỗi khung hình chỉ còn việc dán ảnh.
"""
import math
from dataclasses import dataclass
import pygame
from settings import *
from assets import shared_sprite
from command import DASH, HOMING, SHIELD, SPREAD
from game_clock import game_clock

SCALE = 4
PANEL_COLOR = (16, 22, 20, 205)
PANEL_BORDER = (150, 170, 150, 150)
BAR_BACK = (22, 24, 24, 230)
HP_COLOR = (72, 208, 98)
ENEMY_HP_COLOR = (232, 78, 68)
MP_COLOR = (62, 156, 255)
GOLD = (255, 216, 92)
WARNING_COLOR = (255, 96, 84)
DISABLED_COLOR = (128, 132, 132)

SLOT_SIZE = 72
SLOT_GAP = 10
SLOT_TEXT_SIZE = 12


# ----------------------------------------------------------------------
# Khối dựng cơ bản
# ----------------------------------------------------------------------
def get_font(size, bold=True):
    return shared_sprite(("font", size, bold), lambda: pygame.font.SysFont('tahoma', size, bold=bold))


def get_text(text, size, color, bold=True):
    return shared_sprite(("text", text, size, color, bold), lambda: get_font(size, bold).render(text, True, color))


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
    "cross": [_stroke([(0, -0.62), (0, 0.62)], 0.5), _stroke([(-0.62, 0), (0.62, 0)], 0.5)],
    "bolt": [_shape([(0.3, -1), (-0.6, 0.16), (-0.06, 0.16), (-0.3, 1), (0.6, -0.2), (0.06, -0.2)])],
    "star": [_shape(_star_points())],
}


def get_icon(name, size, color):
    def paint(big):
        middle = unit = big.get_width() / 2
        for part in ICONS[name]:
            part(lambda point: (middle + point[0] * unit, middle + point[1] * unit), unit, big, color)
    return shared_sprite(("icon", name, size, color), lambda: smooth_image((size, size), color, paint))


# ----------------------------------------------------------------------
# HUD
# ----------------------------------------------------------------------
@dataclass(frozen=True)
class Skill:
    name: str   # Vừa là tên trong Command, vừa là tên icon và tiền tố thuộc tính của Tank
    label: str
    key: str
    color: tuple

    def get_remaining(self, player):
        """Số mili giây còn phải chờ hồi chiêu."""
        ready_time = getattr(player, f"last_{self.name}_time") + self.get_cooldown(player)
        return max(0, ready_time - game_clock.get_ticks())

    def get_cooldown(self, player):
        return getattr(player, f"{self.name}_cooldown")

    def has_energy(self, player):
        return player.mp >= getattr(player, f"{self.name}_cost")


SKILLS = [
    Skill(DASH, "LƯỚT", "SPACE", (255, 222, 84)),
    Skill(SHIELD, "KHIÊN", "E", (124, 212, 255)),
    Skill(SPREAD, "CHÙM", "Q", (255, 164, 66)),
    Skill(HOMING, "ĐUỔI", "CH.PHẢI", (255, 118, 206)),
]


class Hud:
    def __init__(self):
        self.clear()

    def clear(self):
        self._warning = None        # (tên kỹ năng, lúc bấm) khi bấm mà không đủ năng lượng

    def check_energy(self, player, skills):
        """Gọi trước khi xe thực hiện lệnh: ghi nhận kỹ năng không dùng được chỉ vì thiếu năng lượng."""
        for skill in SKILLS:
            if skill.name in skills and not skill.get_remaining(player) and not skill.has_energy(player):
                self._warning = (skill.name, game_clock.get_ticks())

    def get_warning(self):
        if self._warning and game_clock.get_ticks() - self._warning[1] < ENERGY_WARNING_TIME:
            return self._warning[0]
        return None

    def draw(self, screen, game):
        self.draw_counter(screen, "left", "Điểm", game.score, GOLD)
        self.draw_counter(screen, "right", "Địch còn", TOTAL_ENEMIES - game.enemies_killed, (255, 142, 128))
        if game.player.hp > 0:
            self.draw_skills(screen, game.player)

    def draw_counter(self, screen, side, label, value, color):
        label_image = get_text(label, 18, (214, 222, 214), bold=False)
        value_image = get_text(str(value), 22, color)
        # Khung rộng cố định theo số 3 chữ số để không co giãn khi điểm tăng
        width = label_image.get_width() + get_text("000", 22, color).get_width() + 38
        rect = pygame.Rect(12, 12, width, 40)
        if side == "right":
            rect.right = WIDTH - 12
        screen.blit(rounded_box(rect.size, 11, PANEL_COLOR, PANEL_BORDER, 1), rect)
        screen.blit(label_image, label_image.get_rect(midleft=(rect.x + 14, rect.centery)))
        screen.blit(value_image, value_image.get_rect(midright=(rect.right - 14, rect.centery)))

    def draw_skills(self, screen, player):
        warning = self.get_warning()
        total = len(SKILLS) * SLOT_SIZE + (len(SKILLS) - 1) * SLOT_GAP
        rect = pygame.Rect((WIDTH - total) // 2, HEIGHT - SLOT_SIZE - 18, SLOT_SIZE, SLOT_SIZE)
        for skill in SKILLS:
            remaining = skill.get_remaining(player)
            has_energy = skill.has_energy(player)
            screen.blit(get_slot(skill, has_energy, not remaining), rect)
            if remaining:
                height = math.ceil(SLOT_SIZE * remaining / skill.get_cooldown(player))
                shade = rounded_box(rect.size, 12, (0, 0, 0, 135))
                screen.blit(shade, (rect.x, rect.bottom - height), (0, SLOT_SIZE - height, SLOT_SIZE, height))
                blit_center(screen, get_text(f"{remaining / 1000:.1f}", 24, WHITE), rect.center)
            if warning == skill.name:
                screen.blit(rounded_box(rect.size, 12, (*WARNING_COLOR, 60), (*WARNING_COLOR, 255), 3), rect)
            if not has_energy:
                blit_center(screen, get_energy_badge(), (rect.right - 2, rect.y - 1))
            rect = rect.move(SLOT_SIZE + SLOT_GAP, 0)
        if warning:
            text = get_text("Không đủ năng lượng", 16, (255, 190, 180))
            box = rounded_box((text.get_width() + 28, 32), 10, PANEL_COLOR, (*WARNING_COLOR, 220), 1)
            center = (WIDTH // 2, HEIGHT - SLOT_SIZE - 46)
            blit_center(screen, box, center)
            blit_center(screen, text, center)


def get_slot(skill, enabled, show_icon):
    """Ô kỹ năng đã vẽ đủ khung, phím, tên và icon. Thiếu năng lượng thì ngả xám."""
    def create():
        color = skill.color if enabled else DISABLED_COLOR
        slot = rounded_box((SLOT_SIZE, SLOT_SIZE), 12, PANEL_COLOR, color).copy()
        middle = SLOT_SIZE // 2
        blit_center(slot, get_text(skill.key, SLOT_TEXT_SIZE, (226, 230, 226) if enabled else DISABLED_COLOR), (middle, 13))
        blit_center(slot, get_text(skill.label, SLOT_TEXT_SIZE, color), (middle, SLOT_SIZE - 13))
        if show_icon:
            blit_center(slot, get_icon(skill.name, 28, color), (middle, middle))
        return slot
    return shared_sprite(("slot", skill, enabled, show_icon), create)


def get_energy_badge():
    """Huy hiệu tia sét nhỏ ở góc ô: đang thiếu năng lượng."""
    def create():
        badge = rounded_box((22, 22), 11, (*MP_COLOR, 255), (14, 26, 44, 255)).copy()
        blit_center(badge, get_icon("bolt", 14, WHITE), (11, 11))
        return badge
    return shared_sprite("energy badge", create)


def prepare():
    """Dựng sẵn để không bị khựng ở lần đầu hồi chiêu hoặc thiếu năng lượng giữa trận."""
    for skill in SKILLS:
        for enabled in (True, False):
            for show_icon in (True, False):
                get_slot(skill, enabled, show_icon)
    get_energy_badge()
