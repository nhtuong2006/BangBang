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
from tank_cards import build_cards, draw_tip, get_tip
from tanks import TANK_TYPES
from ui import (DISABLED_COLOR, GOLD, PANEL_COLOR, SCALE, TITLE_GOLD, TITLE_RED, TITLE_WHITE,
                blit_center, get_outlined_text, get_text, get_title, rounded_box, smooth_image)

GREEN_BUTTON = (52, 142, 66)
RED_BUTTON = (142, 58, 50)
DARK_BUTTON = (44, 56, 52)
CENTER = WIDTH // 2
SELECT_HINT = "Bấm vào thẻ, phím số hoặc phím ← → để chọn. Rê chuột vào biểu tượng kỹ năng để xem giải thích"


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
        label = self.label() if callable(self.label) else self.label
        image = get_button_image(label, self.key, self.rect.size, self.color, hovered, self.is_selected())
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


class Menu:
    def __init__(self, game):
        self.game = game
        self._pressed = None        # Nút đang được giữ chuột
        self._dragging = None       # Thanh đang được kéo
        self._hovered = None        # Nút chuột đang chỉ vào, để chỉ kêu một lần
        big, small = (300, 58), (300, 48)

        def difficulty_button(i, name):
            return Button(name, str(i + 1), (CENTER + (i - 1) * 140, 376), (128, 46), DARK_BUTTON,
                          lambda: game.set_difficulty(name), lambda: game.difficulty == name)

        def mute_button(y):
            return Button(lambda: "Mở tiếng" if game.storage.muted else "Tắt tiếng", "M", (CENTER, y), (170, 36), DARK_BUTTON, game.toggle_mute)

        def volume_sliders(y):
            storage = game.storage
            return [Slider("Nhạc", y, lambda: storage.music_volume, lambda value: game.audio.set_music_volume(value)),
                    Slider("Hiệu ứng", y + 36, lambda: storage.effects_volume, lambda value: game.audio.set_effects_volume(value))]

        self.sliders = {"START_MENU": volume_sliders(606), "PAUSED": volume_sliders(536)}
        end_buttons = [Button("Chơi lại", "R", (CENTER, 440), big, GREEN_BUTTON, game.start),
                       Button("Về menu", "Q", (CENTER, 510), small, DARK_BUTTON, game.go_to_menu)]
        self.cards = build_cards(game.set_tank, lambda: game.tank)
        self.buttons = {
            "TANK_SELECT": self.cards + [Button("Quay lại", "ESC", (CENTER - 168, 660), (220, 58), DARK_BUTTON, game.go_to_menu),
                                         Button("Vào trận", "ENTER", (CENTER + 118, 660), big, GREEN_BUTTON, game.start)],
            "START_MENU": [difficulty_button(i, name) for i, name in enumerate(DIFFICULTIES)] + [
                Button("Bắt đầu", "ENTER", (CENTER, 460), big, GREEN_BUTTON, game.choose_tank),
                Button("Thoát", "ESC", (CENTER, 530), small, RED_BUTTON, game.quit), mute_button(688)],
            "PAUSED": [Button("Tiếp tục", "ESC", (CENTER, 400), big, GREEN_BUTTON, game.resume),
                       Button("Về menu", "Q", (CENTER, 470), small, DARK_BUTTON, game.go_to_menu), mute_button(620)],
            "GAME_OVER": end_buttons,
            "VICTORY": end_buttons,
        }

    def get_buttons(self):
        """Các nút đang hiện trên màn hình."""
        return [] if self.is_waiting() else self.buttons.get(self.game.game_state, [])

    def get_sliders(self):
        return self.sliders.get(self.game.game_state, [])

    def is_waiting(self):
        """Vừa hết trận: chưa hiện bảng để thấy trọn vụ nổ và người đang bắn dồn dập không bấm nhầm."""
        return self.game.game_state in ("GAME_OVER", "VICTORY") and self.game.end_time < END_SCREEN_DELAY

    def handle_event(self, event):
        """Nút chỉ có tác dụng khi NHẢ chuột, nhờ đó bấm "Tiếp tục" không bắn ra viên đạn nào."""
        if self._dragging not in self.get_sliders(): # Đổi màn hình trong lúc đang kéo
            self._dragging = None
        if event.type == pygame.MOUSEMOTION:
            if self._dragging:
                self._dragging.drag(event.pos[0])
                return
            hovered = self.find_button(event.pos)
            if hovered and hovered is not self._hovered:
                self.game.audio.hover()
            self._hovered = hovered
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self._pressed = self.find_button(event.pos)
            self._dragging = next((slider for slider in self.get_sliders() if slider.area.collidepoint(event.pos)), None)
            if self._dragging:
                self._dragging.drag(event.pos[0])
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1 and self._dragging:
            self._dragging = None
            self.game.storage.save()
            self.game.audio.click() # Nghe thử độ to vừa chọn
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            button, self._pressed = self._pressed, None
            if button and button is self.find_button(event.pos):
                button.action()

    def find_button(self, position):
        return next((button for button in self.get_buttons() if button.rect.collidepoint(position)), None)

    def get_record_text(self):
        record = self.game.storage.records[self.game.difficulty]
        if not record["wave"]:
            return f"Chưa có kỷ lục mức {self.game.difficulty}"
        used = self.game.storage.record_tanks[self.game.difficulty]
        score, wave = f"{record['score']} điểm", f"tới đợt {record['wave']}/{len(WAVES)}"
        by_score, by_wave = (TANK_TYPES[used[name]].name for name in ("score", "wave"))
        if not record["score"] or by_score == by_wave:
            return f"Kỷ lục mức {self.game.difficulty}: {score}, {wave} ({by_wave})"
        return f"Kỷ lục mức {self.game.difficulty}: {score} ({by_score}), {wave} ({by_wave})"

    def prepare(self):
        """Dựng sẵn các thẻ tank để mở màn chọn tank không bị khựng."""
        for card in self.cards:
            for hovered in (True, False):
                for selected in (True, False):
                    card.get_image(hovered, selected)
            for skill in card.kind.skills:
                get_tip(skill)

    def find_skill(self, position):
        """(kỹ năng, ô của nó) dưới con chuột ở màn chọn tank."""
        if self.game.game_state != "TANK_SELECT":
            return None
        return next(filter(None, (card.find_skill(position) for card in self.cards)), None)

    # --- Vẽ ---
    def draw(self, screen):
        state = self.game.game_state
        if self.is_waiting():
            return
        if state == "START_MENU":
            screen.blit(shared_sprite("menu background", lambda: build_background(self.game.walls)), (0, 0))
            blit_center(screen, get_title("BANG BANG 2D", 92, TITLE_GOLD), (CENTER, 206))
            blit_center(screen, get_text("Độ khó", 18, (222, 230, 220), bold=False), (CENTER, 332))
            blit_center(screen, get_text(self.get_record_text(), 15, GOLD, bold=False), (CENTER, 415))
        elif state == "TANK_SELECT":
            screen.blit(shared_sprite("menu background", lambda: build_background(self.game.walls)), (0, 0))
            screen.blit(shared_sprite("select dim", lambda: build_dim(90)), (0, 0))
            blit_center(screen, get_title("CHỌN TANK", 50, TITLE_GOLD), (CENTER, 58))
            blit_center(screen, get_text(self.get_record_text(), 15, GOLD, bold=False), (CENTER, 108))
            blit_center(screen, get_text(SELECT_HINT, 14, (190, 202, 190), bold=False), (CENTER, 716))
        elif state == "COUNTDOWN": # Phía dưới xe, nhường chỗ cho chữ báo đợt ở phía trên
            blit_center(screen, get_title(str(self.game.get_countdown()), 120, TITLE_GOLD), (CENTER, 530))
            blit_center(screen, get_outlined_text("ESC: tạm dừng", 16, WHITE), (CENTER, 612))
        elif state in ("PAUSED", "GAME_OVER", "VICTORY"):
            screen.blit(shared_sprite("dim", build_dim), (0, 0))
            if state == "PAUSED":
                self.draw_panel(screen, 442, 434)
                blit_center(screen, get_title("TẠM DỪNG", 52, TITLE_WHITE), (CENTER, 300))
            else:
                self.draw_panel(screen, 390, 400)
                won = state == "VICTORY"
                title = get_title("CHIẾN THẮNG!" if won else "GAME OVER", 56, TITLE_GOLD if won else TITLE_RED)
                blit_center(screen, title, (CENTER, 256))
                self.draw_result(screen, 336)
                if self.game.is_new_record:
                    blit_center(screen, get_title("KỶ LỤC MỚI!", 26, TITLE_GOLD), (CENTER, 387))
                else:
                    blit_center(screen, get_text(self.get_record_text(), 15, GOLD, bold=False), (CENTER, 387))
        hovered = self.find_button(pygame.mouse.get_pos())
        for button in self.get_buttons():
            held = button is self._pressed
            button.draw(screen, button is hovered, held and button is hovered)
        for slider in self.get_sliders():
            active = slider is self._dragging or slider.area.collidepoint(pygame.mouse.get_pos())
            slider.draw(screen, active, self.game.storage.muted)
        pointed = self.find_skill(pygame.mouse.get_pos())
        if pointed:
            draw_tip(screen, *pointed)

    def draw_panel(self, screen, center_y, height):
        blit_center(screen, rounded_box((500, height), 22, (*PANEL_COLOR[:3], 225), (150, 170, 150, 170)), (CENTER, center_y))

    def draw_result(self, screen, center_y):
        game = self.game
        columns = [("Điểm", str(game.score), GOLD), ("Tới đợt", f"{game.waves.number}/{len(WAVES)}", GOLD),
                   ("Đã hạ", str(game.enemies_killed), WHITE), ("Độ khó", game.difficulty, WHITE)]
        for i, (label, value, color) in enumerate(columns):
            x = CENTER + (i - 1.5) * 112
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
        fx=fx, player=player, enemies=enemies, walls=walls, tracks=[], items=[], gadgets=[], explosions=[],
        bushes=[Bush(left + 740, top + 432, 256, 256, 'bush1.png'), Bush(left - 30, top + 380, 230, 230, 'bush2.png'),
                Bush(left + 560, top - 60, 230, 230, 'bush3.png')],
        player_bullets=flying, enemy_bullets=[], get_camera=lambda: (left, top),
        get_visible_wreck=lambda: None)
    image = pygame.Surface((WIDTH, HEIGHT)).convert()
    renderer = Renderer(image)
    for _ in range(12): # Đủ để bụi cỏ mờ đi quanh xe
        renderer.draw(scene)
    image.blit(build_dim(115), (0, 0))
    return image
