"""HUD trong trận: ô điểm, thanh kỹ năng. Khung nào che mất xe thì tự mờ đi."""
import math
from dataclasses import dataclass
import pygame
from settings import *
from assets import shared_sprite
from base_tank import visible_tanks
from command import DASH, HOMING, SHIELD, SPREAD
from game_clock import game_clock
from ui import (DISABLED_COLOR, GOLD, MP_COLOR, PANEL_BORDER, PANEL_COLOR, WARNING_COLOR,
                blit_center, get_icon, get_text, rounded_box)

HUD_MARGIN = 12
LAYER_MARGIN = 14               # Chừa chỗ cho huy hiệu nhô ra khỏi khung
SLOT_SIZE = 72
SLOT_GAP = 10
SLOT_TEXT_SIZE = 12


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
SKILLS_RECT = pygame.Rect(0, 0, len(SKILLS) * (SLOT_SIZE + SLOT_GAP) - SLOT_GAP, SLOT_SIZE)
SKILLS_RECT.midbottom = (WIDTH // 2, HEIGHT - 18)


class Hud:
    def __init__(self):
        self._layers = {}           # Mặt vẽ tạm cho các khung đang mờ, theo kích thước
        self.clear()

    def clear(self):
        self._warning = None        # (tên kỹ năng, lúc bấm) khi bấm mà không đủ năng lượng
        self._alphas = {}           # Độ rõ hiện tại của từng khung

    def check_energy(self, player, skills):
        """Gọi trước khi xe thực hiện lệnh: ghi nhận kỹ năng không dùng được chỉ vì thiếu năng lượng."""
        for skill in SKILLS:
            if skill.name in skills and not skill.get_remaining(player) and not skill.has_energy(player):
                self._warning = (skill.name, game_clock.get_ticks())

    def get_warning(self):
        if self._warning and game_clock.get_ticks() - self._warning[1] < ENERGY_WARNING_TIME:
            return self._warning[0]
        return None

    def get_alpha(self, name):
        return self._alphas.get(name, 255)

    # --- Các khung ---
    def get_panels(self, game):
        """Danh sách (tên, vùng trên màn hình, hàm vẽ). Hàm vẽ nhận mặt vẽ và vùng của khung trên mặt đó."""
        panels = [
            get_counter("score", "left", "Điểm", game.score, GOLD),
            get_counter("enemies", "right", "Địch còn", TOTAL_ENEMIES - game.enemies_killed, (255, 142, 128)),
        ]
        if game.player.hp > 0:
            panels.append(("skills", SKILLS_RECT, lambda surface, rect: self.draw_skills(surface, rect, game.player)))
        return panels

    def draw(self, screen, game):
        camera = game.get_camera()
        # Chỉ tính xe nhìn thấy được: khung mờ đi vì một xe đang nấp thì sẽ lộ chỗ nấp
        tanks = visible_tanks(game.enemies) + ([game.player] if game.player.hp > 0 else [])
        areas = [get_tank_area(tank, camera) for tank in tanks]
        for name, rect, paint in self.get_panels(game):
            self.draw_panel(screen, name, rect, paint, rect.collidelist(areas) != -1)
        if game.player.hp > 0 and self.get_warning():
            self.draw_warning(screen)

    def draw_panel(self, screen, name, rect, paint, covering):
        """Vẽ một khung, mờ dần khi nó đang che xe."""
        alpha = self.get_alpha(name)
        alpha = max(HUD_FADED_ALPHA, alpha - HUD_FADE_SPEED) if covering else min(255, alpha + HUD_FADE_SPEED)
        self._alphas[name] = alpha
        if alpha == 255:
            paint(screen, rect)
            return
        # Vẽ ra lớp riêng rồi làm mờ cả lớp, để các phần chồng nhau không bị đậm nhạt khác nhau
        area = rect.inflate(2 * LAYER_MARGIN, 2 * LAYER_MARGIN)
        if area.size not in self._layers:
            self._layers[area.size] = pygame.Surface(area.size, pygame.SRCALPHA)
        layer = self._layers[area.size]
        layer.fill((0, 0, 0, 0))
        paint(layer, rect.move(-area.x, -area.y))
        layer.set_alpha(alpha)
        screen.blit(layer, area)

    def draw_skills(self, surface, area, player):
        warning = self.get_warning()
        rect = pygame.Rect(area.topleft, (SLOT_SIZE, SLOT_SIZE))
        for skill in SKILLS:
            remaining = skill.get_remaining(player)
            has_energy = skill.has_energy(player)
            surface.blit(get_slot(skill, has_energy, not remaining), rect)
            if remaining:
                height = math.ceil(SLOT_SIZE * remaining / skill.get_cooldown(player))
                shade = rounded_box(rect.size, 12, (0, 0, 0, 135))
                surface.blit(shade, (rect.x, rect.bottom - height), (0, SLOT_SIZE - height, SLOT_SIZE, height))
                blit_center(surface, get_text(f"{remaining / 1000:.1f}", 24, WHITE), rect.center)
            if warning == skill.name:
                surface.blit(rounded_box(rect.size, 12, (*WARNING_COLOR, 60), (*WARNING_COLOR, 255), 3), rect)
            if not has_energy:
                blit_center(surface, get_energy_badge(), (rect.right - 2, rect.y - 1))
            rect = rect.move(SLOT_SIZE + SLOT_GAP, 0)

    def draw_warning(self, screen):
        text = get_text("Không đủ năng lượng", 16, (255, 190, 180))
        box = rounded_box((text.get_width() + 28, 32), 10, PANEL_COLOR, (*WARNING_COLOR, 220), 1)
        center = (WIDTH // 2, SKILLS_RECT.top - 28)
        blit_center(screen, box, center)
        blit_center(screen, text, center)


def get_tank_area(tank, camera):
    """Phần màn hình mà một xe chiếm, tính cả thanh máu phía trên."""
    half = tank.size // 2
    return pygame.Rect(tank.x - camera[0] - half, tank.y - camera[1] - half - HP_BAR_OFFSET, tank.size, tank.size + HP_BAR_OFFSET)


def get_counter(name, side, label, value, color):
    """Ô chữ kèm số ở góc trên."""
    label_image = get_text(label, 18, (214, 222, 214), bold=False)
    value_image = get_text(str(value), 22, color)
    # Khung rộng cố định theo số 3 chữ số để không co giãn khi điểm tăng
    width = label_image.get_width() + get_text("000", 22, color).get_width() + 38
    area = pygame.Rect(HUD_MARGIN, HUD_MARGIN, width, 40)
    if side == "right":
        area.right = WIDTH - HUD_MARGIN

    def paint(surface, rect):
        surface.blit(rounded_box(rect.size, 11, PANEL_COLOR, PANEL_BORDER, 1), rect)
        surface.blit(label_image, label_image.get_rect(midleft=(rect.x + 14, rect.centery)))
        surface.blit(value_image, value_image.get_rect(midright=(rect.right - 14, rect.centery)))
    return name, area, paint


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
