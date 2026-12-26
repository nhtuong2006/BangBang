"""Các màn hình ngoài trận: menu chính, tạm dừng, thắng/thua. Nút bấm gọi đúng các hàm mà phím tắt gọi."""
import math
import random
from types import SimpleNamespace
import pygame
from settings import *
from assets import shared_sprite
from bullet import Bullet, HomingBullet
from bush import Bush
from enemy import EnemyTank, KamikazeEnemy, SniperEnemy
from fx import Effects
from renderer import Renderer
from tank import Tank
from ui import GOLD, PANEL_COLOR, SCALE, blit_center, get_text, rounded_box, smooth_image

GREEN_BUTTON = (52, 142, 66)
RED_BUTTON = (142, 58, 50)
DARK_BUTTON = (44, 56, 52)
TITLE_GOLD = ((255, 240, 150), (244, 150, 36))      # Màu (trên, dưới) của chữ tiêu đề
TITLE_RED = ((255, 150, 126), (206, 42, 36))
TITLE_WHITE = ((255, 255, 255), (178, 200, 190))
CENTER = WIDTH // 2


class Button:
    def __init__(self, label, key, center, size, color, action, is_selected=None):
        self.label = label
        self.key = key              # Tên phím tắt ghi trên nút
        self.rect = pygame.Rect((0, 0), size)
        self.rect.center = center
        self.color = color
        self.action = action
        self.is_selected = is_selected or (lambda: False)

    def draw(self, screen, hovered, pressed):
        image = get_button_image(self.label, self.key, self.rect.size, self.color, hovered, self.is_selected())
        screen.blit(image, self.rect.move(0, 2 if pressed else 0))


class Menu:
    def __init__(self, game):
        self.game = game
        self._pressed = None        # Nút đang được giữ chuột
        big, small = (300, 58), (300, 48)

        def difficulty_button(i, name):
            return Button(name, str(i + 1), (CENTER + (i - 1) * 140, 376), (128, 46), DARK_BUTTON,
                          lambda: game.set_difficulty(name), lambda: game.difficulty == name)

        end_buttons = [Button("Chơi lại", "R", (CENTER, 440), big, GREEN_BUTTON, game.start),
                       Button("Về menu", "Q", (CENTER, 510), small, DARK_BUTTON, game.go_to_menu)]
        self.buttons = {
            "START_MENU": [difficulty_button(i, name) for i, name in enumerate(DIFFICULTIES)] + [
                Button("Bắt đầu", "ENTER", (CENTER, 460), big, GREEN_BUTTON, game.start),
                Button("Thoát", "ESC", (CENTER, 530), small, RED_BUTTON, game.quit)],
            "PAUSED": [Button("Tiếp tục", "ESC", (CENTER, 400), big, GREEN_BUTTON, game.resume),
                       Button("Về menu", "Q", (CENTER, 470), small, DARK_BUTTON, game.go_to_menu)],
            "GAME_OVER": end_buttons,
            "VICTORY": end_buttons,
        }

    def get_buttons(self):
        """Các nút đang hiện trên màn hình."""
        return [] if self.is_waiting() else self.buttons.get(self.game.game_state, [])

    def is_waiting(self):
        """Vừa hết trận: chưa hiện bảng để thấy trọn vụ nổ và người đang bắn dồn dập không bấm nhầm."""
        return self.game.game_state in ("GAME_OVER", "VICTORY") and self.game.end_time < END_SCREEN_DELAY

    def handle_event(self, event):
        """Nút chỉ có tác dụng khi NHẢ chuột, nhờ đó bấm "Tiếp tục" không bắn ra viên đạn nào."""
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self._pressed = self.find_button(event.pos)
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            button, self._pressed = self._pressed, None
            if button and button is self.find_button(event.pos):
                button.action()

    def find_button(self, position):
        return next((button for button in self.get_buttons() if button.rect.collidepoint(position)), None)

    # --- Vẽ ---
    def draw(self, screen):
        state = self.game.game_state
        if self.is_waiting():
            return
        if state == "START_MENU":
            screen.blit(shared_sprite("menu background", lambda: build_background(self.game.walls)), (0, 0))
            blit_center(screen, get_title("BANG BANG 2D", 92, TITLE_GOLD), (CENTER, 206))
            blit_center(screen, get_text("Độ khó", 18, (222, 230, 220), bold=False), (CENTER, 332))
        elif state in ("PAUSED", "GAME_OVER", "VICTORY"):
            screen.blit(shared_sprite("dim", build_dim), (0, 0))
            if state == "PAUSED":
                self.draw_panel(screen, 390, 330)
                blit_center(screen, get_title("TẠM DỪNG", 52, TITLE_WHITE), (CENTER, 300))
            else:
                self.draw_panel(screen, 390, 400)
                won = state == "VICTORY"
                title = get_title("CHIẾN THẮNG!" if won else "GAME OVER", 56, TITLE_GOLD if won else TITLE_RED)
                blit_center(screen, title, (CENTER, 256))
                self.draw_result(screen, 340)
        hovered = self.find_button(pygame.mouse.get_pos())
        for button in self.get_buttons():
            held = button is self._pressed
            button.draw(screen, button is hovered, held and button is hovered)

    def draw_panel(self, screen, center_y, height):
        blit_center(screen, rounded_box((500, height), 22, (*PANEL_COLOR[:3], 225), (150, 170, 150, 170)), (CENTER, center_y))

    def draw_result(self, screen, center_y):
        game = self.game
        columns = [("Điểm", str(game.score), GOLD), ("Đã hạ", f"{game.enemies_killed}/{TOTAL_ENEMIES}", WHITE),
                   ("Độ khó", game.difficulty, WHITE)]
        for i, (label, value, color) in enumerate(columns):
            x = CENTER + (i - 1) * 140
            blit_center(screen, get_text(label, 16, (176, 190, 178), bold=False), (x, center_y - 16))
            blit_center(screen, get_text(value, 26, color), (x, center_y + 12))


# ----------------------------------------------------------------------
# Dựng sẵn một lần
# ----------------------------------------------------------------------
def _lighter(color, amount):
    return tuple(min(255, c + amount) for c in color)


def get_button_image(label, key, size, color, hovered, selected):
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
        key_text = get_text(key, 12, (226, 232, 226))
        chip = rounded_box((max(24, key_text.get_width() + 14), 22), 6, (0, 0, 0, 110))
        chip_rect = chip.get_rect(midright=(width - 12, height // 2))
        image.blit(chip, chip_rect)
        blit_center(image, key_text, chip_rect.center)
        # Nút hẹp thì canh chữ vào giữa phần còn trống bên trái ô phím
        middle = width // 2 if width > 200 else (chip_rect.left + 8) // 2
        text_size = 24 if height > 50 else 20
        blit_center(image, get_text(label, text_size, (0, 0, 0)), (middle + 1, height // 2 + 1))
        blit_center(image, get_text(label, text_size, GOLD if selected else WHITE), (middle, height // 2 - 1))
        return image
    return shared_sprite(("button", label, key, size, color, hovered, selected), create)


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


def build_dim(alpha=150):
    dim = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    dim.fill((6, 12, 8, alpha))
    return dim


def build_background(walls):
    """Một cảnh trong trận (xe, bụi cỏ, đạn, nổ) được làm tối. Dùng đồ vật riêng, không đụng tới ván đấu."""
    def place(tank, body_angle, aim_angle):
        tank.body_angle = body_angle
        tank.angle_rad = math.radians(aim_angle)
        tank.draw_bars = lambda *args: None # Ảnh nền không cần thanh máu
        return tank

    left, top = 60, 150
    player = place(Tank(left + 190, top + 600), -30, -28)
    shooter = place(EnemyTank(left + 880, top + 345), 170, 158)
    hidden = place(EnemyTank(left + 868, top + 560), 200, 196)
    enemies = [shooter, hidden, place(SniperEnemy(left + 72, top + 340), 60, 20), place(KamikazeEnemy(left + 660, top + 670), 190, 0)]
    fx = Effects()
    fx.rng = random.Random(5)
    muzzle = player.get_muzzle([])
    bullet = Bullet(*muzzle, player.angle_rad)
    fx.shot(player, bullet)
    fx.shot(shooter, Bullet(*shooter.get_muzzle([]), shooter.angle_rad))
    flying = [HomingBullet(muzzle[0] + math.cos(player.angle_rad) * 110, muzzle[1] + math.sin(player.angle_rad) * 110, player.angle_rad)]
    scene = SimpleNamespace(
        fx=fx, player=player, enemies=enemies, walls=walls, tracks=[], items=[], explosions=[],
        bushes=[Bush(left + 740, top + 432, 256, 256, 'bush1.png'), Bush(left - 30, top + 380, 230, 230, 'bush2.png'),
                Bush(left + 560, top - 60, 230, 230, 'bush3.png')],
        player_bullets=flying, enemy_bullets=[], get_camera=lambda: (left, top))
    image = pygame.Surface((WIDTH, HEIGHT)).convert()
    renderer = Renderer(image)
    for _ in range(12): # Đủ để bụi cỏ mờ đi quanh xe
        renderer.draw(scene)
    image.blit(build_dim(115), (0, 0))
    return image
