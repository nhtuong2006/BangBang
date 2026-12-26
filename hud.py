"""HUD trong trận: ô điểm, thanh kỹ năng, bảng máu, bản đồ nhỏ, mũi tên chỉ địch, tâm ngắm. Khung nào che mất xe thì tự mờ đi."""
import math
import pygame
from settings import *
from assets import Sprite, shared_sprite
from base_tank import visible_tanks
from game_clock import game_clock
from tanks import TANK_TYPES
from tutorial import find_nearest_bush
from ui import (DISABLED_COLOR, GOLD, MP_COLOR, PANEL_BORDER, PANEL_COLOR, TITLE_GOLD, TITLE_RED, WARNING_COLOR,
                blit_center, get_hp_color, get_icon, get_outlined_text, get_text, get_title, rounded_box, smooth_image)

HUD_MARGIN = 12
BANNER_Y = 190                  # Chữ báo đợt, phía trên xe người chơi
BANNER_FADE = 300
BOSS_RECT = pygame.Rect(WIDTH // 2 - 240, HUD_MARGIN, 480, 44) # Lọt giữa hai ô chữ ở góc trên
BOSS_WARNING = "BOSS XUẤT HIỆN"
LAYER_MARGIN = 14               # Chừa chỗ cho huy hiệu nhô ra khỏi khung
SLOT_SIZE = 72
SLOT_GAP = 10
SLOT_TEXT_SIZE = 12
VITALS_RECT = pygame.Rect(HUD_MARGIN, HEIGHT - HUD_MARGIN - 76, 236, 76)
VITALS_BAR = (176, 20)
MINIMAP_RECT = pygame.Rect(WIDTH - HUD_MARGIN - 172, HEIGHT - HUD_MARGIN - 130, 170, 128)
MINIMAP_FRAME = MINIMAP_RECT.inflate(4, 4)
ARROW_INSET = 26                # Mũi tên cách mép màn hình chừng này
ARROW_SIZE = 30
TRAIL_DELAY = 350               # Phần máu vừa mất đứng yên bấy lâu rồi mới tụt
TRAIL_SPEED = 45                # Máu mỗi giây


SKILLS = TANK_TYPES[DEFAULT_TANK].skills # Tank nào cũng có đúng chừng này ô
SKILLS_RECT = pygame.Rect(0, 0, len(SKILLS) * (SLOT_SIZE + SLOT_GAP) - SLOT_GAP, SLOT_SIZE)
SKILLS_RECT.midbottom = (WIDTH // 2, HEIGHT - 18)


class Hud:
    def __init__(self):
        self._minimap = None        # (tường, bụi cỏ, ảnh nền đã vẽ)
        self._layers = {}           # Mặt vẽ tạm cho các khung đang mờ, theo kích thước
        self.clear()

    def clear(self):
        self._warning = None        # (tên kỹ năng, lúc bấm) khi bấm mà không đủ năng lượng
        self._alphas = {}           # Độ rõ hiện tại của từng khung
        self._trail = None          # Mức máu mà vệt trắng đang tụt tới
        self._last_hp = None
        self._hold_until = 0
        self._updated_at = 0

    def update(self, player):
        """Cho vệt trắng của phần máu vừa mất tụt dần theo đồng hồ của ván đấu."""
        now = game_clock.get_ticks()
        if self._last_hp is not None and player.hp < self._last_hp:
            self._hold_until = now + TRAIL_DELAY
        elif self._trail is not None and now > self._hold_until:
            self._trail -= TRAIL_SPEED * (now - self._updated_at) / 1000
        self._trail = max(player.hp, player.max_hp if self._trail is None else self._trail)
        if self._last_hp is not None and player.hp > self._last_hp:
            self._trail = player.hp
        self._last_hp, self._updated_at = player.hp, now

    def get_trail(self, player):
        return player.hp if self._trail is None else max(player.hp, self._trail)

    def check_energy(self, player, skills):
        """Gọi trước khi xe thực hiện lệnh: ghi nhận kỹ năng không dùng được chỉ vì thiếu năng lượng."""
        for skill in player.kind.skills:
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
            get_counter("enemies", "right", f"Đợt {game.waves.number}/{len(WAVES)}   Địch còn", game.waves.get_remaining(), (255, 142, 128)),
        ]
        panels.append(("minimap", MINIMAP_FRAME, lambda surface, rect: self.draw_minimap(surface, rect.inflate(-4, -4), game)))
        boss = game.get_boss()
        if boss:
            panels.append(("boss", BOSS_RECT, lambda surface, rect: self.draw_boss_bar(surface, rect, boss)))
        if game.player.hp > 0:
            panels.append(("vitals", VITALS_RECT, lambda surface, rect: self.draw_vitals(surface, rect, game.player)))
            panels.append(("skills", SKILLS_RECT, lambda surface, rect: self.draw_skills(surface, rect, game.player)))
        if game.tutorial:
            panels += game.tutorial.get_panels()
        return panels

    def draw(self, screen, game):
        camera = game.get_camera()
        # Chỉ tính xe nhìn thấy được: khung mờ đi vì một xe đang nấp thì sẽ lộ chỗ nấp
        tanks = visible_tanks(game.enemies) + ([game.player] if game.player.hp > 0 else [])
        areas = [get_tank_area(tank, camera) for tank in tanks]
        panels = self.get_panels(game)
        for spot, angle in get_arrows(game, camera, [rect for _, rect, _ in panels]):
            shared_sprite("enemy arrow", build_arrow).draw(screen, *spot, math.degrees(angle))
        for name, rect, paint in panels:
            self.draw_panel(screen, name, rect, paint, rect.collidelist(areas) != -1)
        if game.player.hp > 0 and self.get_warning():
            self.draw_warning(screen)
        if game.tutorial and "bush" in game.tutorial.waiting:
            self.draw_bush_pointer(screen, game, camera)
        if game.waves.is_break(game_clock.get_ticks()):
            self.draw_banner(screen, game.waves)
        boss = game.get_boss()
        if boss and boss.is_intro():
            self.draw_boss_warning(screen, boss)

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

    def draw_crosshair(self, screen, position):
        blit_center(screen, get_crosshair(), position)

    def draw_minimap(self, surface, rect, game):
        """Bản đồ nhỏ. Tường và bụi cỏ vẽ sẵn một lần, mỗi khung hình chỉ vẽ phần di chuyển."""
        if self._minimap is None or self._minimap[0] is not game.walls or self._minimap[1] is not game.bushes:
            self._minimap = (game.walls, game.bushes, build_minimap(game.map, game.walls, game.bushes))
        surface.blit(self._minimap[2], rect.inflate(4, 4))

        camera = game.get_camera()
        scale = MINIMAP_RECT.width / MAP_WIDTH
        view = pygame.Rect(*to_minimap(*camera, rect), round(WIDTH * scale), round(HEIGHT * scale)).clip(rect)
        pygame.draw.rect(surface, (226, 236, 226), view, 1)
        for item in game.items:
            if not item.is_dimmed():
                spot = to_minimap(item.x, item.y, rect)
                pygame.draw.circle(surface, WHITE, spot, 3)
                pygame.draw.circle(surface, item.get_color(), spot, 2)
        for enemy in visible_tanks(game.enemies): # Địch đang nấp không được hiện ở đây
            dot = get_boss_dot() if enemy.KIND == "boss" else get_enemy_dot()
            blit_center(surface, dot, to_minimap(enemy.x, enemy.y, rect))
        if game.player.hp > 0:
            x, y = to_minimap(game.player.x, game.player.y, rect)
            shared_sprite("player marker", build_player_marker).draw(surface, x, y, math.degrees(game.player.angle_rad))

    def draw_vitals(self, surface, rect, player):
        """Bảng máu và năng lượng lớn có số."""
        surface.blit(rounded_box(rect.size, 13, PANEL_COLOR, PANEL_BORDER, 1), rect)
        hp_color = get_hp_color(player)
        rows = [("cross", hp_color, player.hp, player.max_hp, self.get_trail(player)),
                ("bolt", MP_COLOR, player.mp, player.max_mp, 0)]
        width, height = VITALS_BAR
        for i, (icon, color, value, maximum, trail) in enumerate(rows):
            bar = pygame.Rect(rect.x + 46, rect.y + 13 + i * 30, width, height)
            blit_center(surface, get_icon(icon, 20, color), (rect.x + 26, bar.centery))
            surface.blit(rounded_box(bar.size, 7, (6, 10, 8, 230)), bar)
            for amount, fill in ((trail, WHITE), (value, color)):
                filled = round((width - 4) * min(1, amount / maximum))
                if filled > 0:
                    surface.blit(rounded_box((filled, height - 4), 5, fill), (bar.x + 2, bar.y + 2))
            text = f"{math.ceil(value) if i == 0 else int(value)}/{maximum}"
            blit_center(surface, get_outlined_text(text, 14, WHITE), bar.center)

    def draw_boss_bar(self, surface, rect, boss):
        """Tên và thanh máu lớn của boss. Vạch ở giữa là mốc nổi giận, qua mốc đó thì viền sáng đỏ."""
        raging = boss.is_raging()
        surface.blit(rounded_box(rect.size, 11, PANEL_COLOR, (*WARNING_COLOR, 255) if raging else (170, 60, 52, 220), 2 if raging else 1), rect)
        blit_center(surface, get_outlined_text(BOSS_NAME, 15, (255, 196, 180)), (rect.centerx, rect.y + 13))
        bar = pygame.Rect(rect.x + 14, rect.y + 24, rect.width - 28, 14)
        surface.blit(rounded_box(bar.size, 6, (6, 10, 8, 230)), bar)
        filled = round((bar.width - 4) * max(0, boss.hp) / boss.max_hp)
        if filled > 0:
            surface.blit(rounded_box((filled, bar.height - 4), 4, (255, 74, 40) if raging else (204, 40, 44)), (bar.x + 2, bar.y + 2))
        mark = bar.x + 2 + round((bar.width - 4) * BOSS_RAGE_HP_RATIO)
        pygame.draw.line(surface, (255, 226, 200), (mark, bar.y + 1), (mark, bar.bottom - 2), 2)

    def draw_boss_warning(self, screen, boss):
        """Chữ cảnh báo trong màn ra mắt, nháy nhẹ."""
        left = boss.intro_until - game_clock.get_ticks()
        fade = min(1, (BOSS_INTRO_TIME - left) / BANNER_FADE, left / BANNER_FADE)
        pulse = 0.85 + 0.15 * math.cos(left / 70)
        for image, y in ((get_title(BOSS_WARNING, 66, TITLE_RED), BANNER_Y), (get_outlined_text(BOSS_NAME, 24, WHITE), BANNER_Y + 60)):
            image.set_alpha(int(255 * max(0, fade) * pulse))
            blit_center(screen, image, (WIDTH // 2, y))
            image.set_alpha(255) # Ảnh dùng chung

    def draw_skills(self, surface, area, player):
        warning = self.get_warning()
        rect = pygame.Rect(area.topleft, (SLOT_SIZE, SLOT_SIZE))
        for skill in player.kind.skills:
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
            self.draw_skill_state(surface, rect, skill, player)
            if not has_energy:
                blit_center(surface, get_energy_badge(), (rect.right - 2, rect.y - 1))
            rect = rect.move(SLOT_SIZE + SLOT_GAP, 0)

    def draw_skill_state(self, surface, rect, skill, player):
        """Vạch sáng cho kỹ năng đang có tác dụng hoặc đang tích lực, chấm cho số lần còn trữ."""
        ratio = player.get_active_ratio(skill.name)
        if skill.name == "charge" and player.get_charge() is not None:
            ratio = player.get_charge()
        if ratio > 0:
            surface.blit(rounded_box(rect.size, 12, (*skill.color, 45), (*skill.color, 255), 3), rect)
            bar = pygame.Rect(rect.x + 10, rect.y + 21, round((SLOT_SIZE - 20) * ratio), 3)
            pygame.draw.rect(surface, WHITE, bar, border_radius=2)
        for i in range(skill.charges if skill.charges > 1 else 0):
            spot = (rect.x + 10, rect.y + 31 + 11 * i)
            pygame.draw.circle(surface, (6, 10, 8), spot, 5)
            pygame.draw.circle(surface, skill.color if i < player.charges[skill.name] else DISABLED_COLOR, spot, 3)

    def draw_banner(self, screen, waves):
        """Chữ lớn báo đợt sắp tới cùng số giây còn được nghỉ, hiện dần và tan dần."""
        now = game_clock.get_ticks()
        fade = min(1, (now - waves.break_started) / BANNER_FADE, (waves.break_until - now) / BANNER_FADE)
        lines = [(get_title(f"ĐỢT {waves.number}/{len(WAVES)}", 72, TITLE_GOLD), BANNER_Y),
                 (get_outlined_text(f"Bắt đầu sau {waves.get_countdown(now)}", 24, WHITE), BANNER_Y + 62)]
        for image, y in lines:
            image.set_alpha(int(255 * max(0, fade)))
            blit_center(screen, image, (WIDTH // 2, y))

    def draw_bush_pointer(self, screen, game, camera):
        """Mũi tên xanh chỉ tới bụi cỏ gần nhất: nhún trên bụi nếu đã thấy bụi, không thì nằm cạnh xe."""
        player, bush = game.player, find_nearest_bush(game.player, game.bushes)
        if not bush:
            return
        arrow = shared_sprite("bush arrow", lambda: build_arrow((14, 44, 18), (128, 240, 120)))
        x, y = bush.rect.centerx - camera[0], bush.rect.centery - camera[1]
        bob = 6 * math.sin(game_clock.get_ticks() / 160)
        if screen.get_rect().inflate(-80, -120).collidepoint(x, y):
            arrow.draw(screen, x, y - bush.leaf_rect.height // 2 - 24 + bob, 90)
        else:
            angle = math.atan2(bush.rect.centery - player.y, bush.rect.centerx - player.x)
            reach = PLAYER_RING_RADIUS + 34 + bob
            arrow.draw(screen, player.x - camera[0] + math.cos(angle) * reach, player.y - camera[1] + math.sin(angle) * reach, math.degrees(angle))

    def draw_warning(self, screen):
        text = get_text("Không đủ năng lượng", 16, (255, 190, 180))
        box = rounded_box((text.get_width() + 28, 32), 10, PANEL_COLOR, (*WARNING_COLOR, 220), 1)
        center = (WIDTH // 2, SKILLS_RECT.top - 28)
        blit_center(screen, box, center)
        blit_center(screen, text, center)


def to_minimap(x, y, rect):
    """Đổi tọa độ trong map sang điểm trên bản đồ nhỏ nằm ở rect."""
    return (rect.x + int(x * rect.width / MAP_WIDTH), rect.y + int(y * rect.height / MAP_HEIGHT))


def get_arrows(game, camera, panels):
    """(vị trí, góc) của mũi tên chỉ tới những địch gần nhất nằm ngoài màn hình. Bỏ qua địch đang nấp."""
    screen = pygame.Rect(0, 0, WIDTH, HEIGHT)
    player = game.player
    if player.hp <= 0:
        return []
    outside = [enemy for enemy in visible_tanks(game.enemies) if not screen.colliderect(get_tank_area(enemy, camera))]
    outside.sort(key=lambda enemy: math.dist((enemy.x, enemy.y), (player.x, player.y)))

    arrows = []
    start_x, start_y = player.x - camera[0], player.y - camera[1]
    inner = screen.inflate(-2 * ARROW_INSET, -2 * ARROW_INSET)
    for enemy in outside[:MAX_ENEMY_ARROWS]:
        dx, dy = enemy.x - player.x, enemy.y - player.y
        # Đi từ xe người chơi về phía địch cho tới khi chạm mép trong của màn hình
        reach = [((inner.right if dx > 0 else inner.left) - start_x) / dx if dx else math.inf,
                 ((inner.bottom if dy > 0 else inner.top) - start_y) / dy if dy else math.inf]
        x, y = start_x + dx * min(reach), start_y + dy * min(reach)
        # Né các khung HUD theo chiều dọc
        for panel in panels:
            if panel.inflate(ARROW_SIZE, ARROW_SIZE).collidepoint(x, y):
                y = panel.bottom + ARROW_SIZE * 0.6 if panel.centery < HEIGHT / 2 else panel.top - ARROW_SIZE * 0.6
        arrows.append(((round(x), round(y)), math.atan2(dy, dx)))
    return arrows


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
            blit_center(slot, get_icon(skill.icon, 28, color), (middle, middle))
        return slot
    return shared_sprite(("slot", skill, enabled, show_icon), create)


def build_minimap(game_map, walls, bushes):
    """Khung bản đồ nhỏ cùng tường và bụi cỏ."""
    image = rounded_box(MINIMAP_FRAME.size, 6, PANEL_COLOR, PANEL_BORDER, 1).copy()
    inside = pygame.Rect((2, 2), MINIMAP_RECT.size)
    ground, leaves, bricks = game_map.minimap
    pygame.draw.rect(image, ground, inside)

    def shrink(rect):
        left, top = to_minimap(*rect.topleft, inside)
        right, bottom = to_minimap(*rect.bottomright, inside)
        return pygame.Rect(left, top, max(2, right - left), max(2, bottom - top))

    for bush in bushes:
        pygame.draw.ellipse(image, leaves, shrink(bush.leaf_rect))
    for wall in walls:
        pygame.draw.rect(image, bricks, shrink(wall.rect))
    return image


def get_enemy_dot():
    """Hình thoi đỏ viền tối: khác hình với mũi nhọn xanh của người chơi."""
    def paint(big):
        middle = big.get_width() // 2
        for color, reach in (((40, 0, 4), middle), ((255, 62, 58), middle - 5)):
            pygame.draw.polygon(big, color, [(middle, middle - reach), (middle + reach, middle), (middle, middle + reach), (middle - reach, middle)])
    return shared_sprite("enemy dot", lambda: smooth_image((9, 9), (40, 0, 4), paint))


def get_boss_dot():
    """Hình đầu lâu đỏ viền vàng, to gấp đôi chấm địch thường."""
    def paint(big):
        s = big.get_width()
        for color, grow in (((40, 0, 4), 0.0), ((255, 206, 84), 0.04), ((214, 24, 30), 0.12)):
            pygame.draw.circle(big, color, (s * 0.5, s * 0.42), s * (0.42 - grow))
            pygame.draw.rect(big, color, (s * (0.24 + grow), s * 0.6, s * (0.52 - 2 * grow), s * (0.4 - grow)), border_radius=round(s * 0.06))
        for x in (0.36, 0.64):
            pygame.draw.circle(big, (30, 0, 4), (s * x, s * 0.44), s * 0.095)
    return shared_sprite("boss dot", lambda: smooth_image((19, 19), (40, 0, 4), paint))


def build_player_marker():
    def paint(big):
        s = big.get_width()
        for color, grow in (((4, 24, 34), 0), ((190, 246, 255), 0.09)):
            pygame.draw.polygon(big, color, [(s * (1 - 1.8 * grow), s * 0.5), (s * (0.05 + grow), s * (0.05 + 1.4 * grow)),
                                             (s * (0.22 + grow), s * 0.5), (s * (0.05 + grow), s * (0.95 - 1.4 * grow))])
    return Sprite(smooth_image((16, 16), (4, 24, 34), paint))


def get_crosshair():
    """Tâm ngắm trắng viền tối: vòng tròn hở, bốn vạch và một chấm giữa."""
    def paint(big):
        middle = big.get_width() // 2
        for color, grow in (((8, 20, 16), 5), (WHITE, 0)):
            pygame.draw.circle(big, color, (middle, middle), 44 + grow, 7 + 2 * grow)
            pygame.draw.circle(big, color, (middle, middle), 6 + grow)
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                bar = pygame.Rect(0, 0, *((26, 7) if dx else (7, 26))).inflate(2 * grow, 2 * grow)
                bar.center = (middle + dx * 52, middle + dy * 52)
                pygame.draw.rect(big, color, bar, border_radius=4)
    return shared_sprite("crosshair", lambda: smooth_image((36, 36), (8, 20, 16), paint))


def build_arrow(dark=(44, 4, 6), bright=(255, 74, 62)):
    """Mũi tên hướng sang phải, mặc định màu đỏ để chỉ địch."""
    def paint(big):
        s = big.get_width()
        for color, grow in ((dark, 0), (bright, 0.09)):
            pygame.draw.polygon(big, color, [(s * (0.98 - 1.6 * grow), s * 0.5), (s * (0.12 + grow), s * (0.08 + 1.5 * grow)),
                                             (s * (0.34 + grow), s * 0.5), (s * (0.12 + grow), s * (0.92 - 1.5 * grow))])
    return Sprite(smooth_image((ARROW_SIZE, ARROW_SIZE), dark, paint))


def get_energy_badge():
    """Huy hiệu tia sét nhỏ ở góc ô: đang thiếu năng lượng."""
    def create():
        badge = rounded_box((22, 22), 11, (*MP_COLOR, 255), (14, 26, 44, 255)).copy()
        blit_center(badge, get_icon("bolt", 14, WHITE), (11, 11))
        return badge
    return shared_sprite("energy badge", create)


def prepare():
    """Dựng sẵn để không bị khựng ở lần đầu hồi chiêu hoặc thiếu năng lượng giữa trận."""
    for skill in (skill for kind in TANK_TYPES.values() for skill in kind.skills):
        for enabled in (True, False):
            for show_icon in (True, False):
                get_slot(skill, enabled, show_icon)
    get_energy_badge()
    get_enemy_dot()
    get_boss_dot()
    get_title(BOSS_WARNING, 66, TITLE_RED)
    for number in range(1, len(WAVES) + 1):
        get_title(f"ĐỢT {number}/{len(WAVES)}", 72, TITLE_GOLD)
    get_crosshair()
    shared_sprite("player marker", build_player_marker)
    shared_sprite("enemy arrow", build_arrow)
