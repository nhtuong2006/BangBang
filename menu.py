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
from game_clock import game_clock
from map_cards import build_map_cards
from maps import DEFAULT_MAP, MAPS
from guide import LIGHT, Guide, draw_enemy, draw_lines, get_enemy
from overlays import Question
from renderer import Renderer
from tank import Tank
from tank_cards import build_cards, draw_tip, get_tip
from tanks import TANK_TYPES
from upgrade_cards import build_upgrade_cards, draw_owned
from ui import GOLD, PANEL_COLOR, TITLE_GOLD, TITLE_RED, TITLE_WHITE, blit_center, get_outlined_text, get_text, get_title, rounded_box
from wall import create_walls
from widgets import CENTER, DARK_BUTTON, GREEN_BUTTON, RED_BUTTON, Button, Slider

UNLOCK_HINT = "Thắng chế độ thường một lần để mở khóa"
ENDLESS_HINT = "Vô tận: cứ 5 đợt có một boss, địch mạnh dần, chỉ dừng khi bạn bị hạ"
OWNED_Y = {"PAUSED": 180, "UPGRADE": 626, "GAME_OVER": 706} # Hàng nâng cấp đã chọn nằm ở đâu trên mỗi màn hình
SELECT_HINT = "Phím ← → hoặc phím số: chọn tank   •   Phím ↑ ↓: chọn map   •   Rê chuột vào biểu tượng kỹ năng để xem giải thích"


class Menu:
    def __init__(self, game):
        self.game = game
        self._pressed = None        # Nút đang được giữ chuột
        self._dragging = None       # Thanh đang được kéo
        self._upgrades = (None, []) # (các nâng cấp đang chờ chọn, thẻ của chúng)
        self.overlay = None         # Bảng đang mở đè lên màn hình, xem overlays.py
        self._hovered = None        # Nút chuột đang chỉ vào, để chỉ kêu một lần
        big, small, half = (300, 58), (300, 48), (196, 48)

        def difficulty_button(i, name):
            return Button(name, str(i + 1), (CENTER + (i - 1) * 140, 332), (128, 46), DARK_BUTTON,
                          lambda: game.set_difficulty(name), lambda: game.difficulty == name)

        def mute_button(y):
            return Button(lambda: "Mở tiếng" if game.storage.muted else "Tắt tiếng", "M", (CENTER, y), (170, 36), DARK_BUTTON, game.toggle_mute)

        def volume_sliders(y):
            storage = game.storage
            return [Slider("Nhạc", y, lambda: storage.music_volume, lambda value: game.audio.set_music_volume(value)),
                    Slider("Hiệu ứng", y + 36, lambda: storage.effects_volume, lambda value: game.audio.set_effects_volume(value))]

        self.sliders = {"START_MENU": volume_sliders(622), "PAUSED": volume_sliders(566)}

        def end_buttons(y):
            return [Button("Chơi lại", "R", (CENTER, y), big, GREEN_BUTTON, game.start),
                    Button("Về menu", "Q", (CENTER, y + 70), small, DARK_BUTTON, game.go_to_menu)]

        self.cards = build_cards(game.set_tank, lambda: game.tank)
        self.map_cards = build_map_cards(game.set_map, lambda: game.chosen_map)
        self.buttons = {
            "TANK_SELECT": self.cards + self.map_cards + [Button("Vào trận", "ENTER", (842, 576), big, GREEN_BUTTON, game.start),
                                                          Button("Quay lại", "ESC", (842, 648), small, DARK_BUTTON, game.go_to_menu)],
            "START_MENU": [difficulty_button(i, name) for i, name in enumerate(DIFFICULTIES)] + [
                Button("Bắt đầu", "ENTER", (CENTER, 418), big, GREEN_BUTTON, game.choose_tank),
                Button("Vô tận", "V", (CENTER, 481), small, DARK_BUTTON, game.choose_endless, is_locked=lambda: not game.storage.has_won),
                Button("Hướng dẫn", "H", (CENTER - 104, 560), half, DARK_BUTTON, self.open_guide),
                Button("Thoát", "ESC", (CENTER + 104, 560), half, RED_BUTTON, game.ask_quit), mute_button(702)],
            "PAUSED": [Button("Tiếp tục", "ESC", (CENTER, 376), big, GREEN_BUTTON, game.resume),
                       Button("Chơi lại", "R", (CENTER - 104, 442), half, DARK_BUTTON, game.ask_restart),
                       Button("Hướng dẫn", "H", (CENTER + 104, 442), half, DARK_BUTTON, self.open_guide),
                       Button("Về menu", "Q", (CENTER, 500), small, DARK_BUTTON, game.ask_leave), mute_button(650)],
            "GAME_OVER": end_buttons(514),
            "VICTORY": end_buttons(440),
        }

    def get_buttons(self):
        """Các nút bấm được lúc này. Có bảng đè lên thì chỉ nút của bảng."""
        return self.overlay.buttons if self.overlay else self.get_screen_buttons()

    def get_screen_buttons(self):
        if self.game.game_state == "UPGRADE":
            return self.get_upgrade_cards() if self.game.is_choosing() else []
        return [] if self.is_waiting() else self.buttons.get(self.game.game_state, [])

    def get_upgrade_cards(self):
        game = self.game
        if self._upgrades[0] is not game.cards:
            self._upgrades = (game.cards, build_upgrade_cards(game.cards, lambda kind: game.player.upgrades.get(kind.id, 0), game.choose_upgrade))
        return self._upgrades[1]

    def get_sliders(self):
        return [] if self.overlay else self.sliders.get(self.game.game_state, [])

    def ask(self, title, note, action):
        self.overlay = Question(title, note, action, self.close_overlay)
        self.game.audio.click()

    def open_guide(self):
        """Đang chơi dở thì xem kỹ năng của chính chiếc xe đang lái."""
        game = self.game
        self.overlay = Guide(game.player.kind.id if game.game_state == "PAUSED" else game.tank, self.close_overlay, game.audio.click, game.ask_practice)
        game.audio.click()

    def close_overlay(self):
        self.overlay = None
        self.game.audio.click()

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
                if self.overlay:
                    self.overlay.hover(hovered)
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

    def get_record_text(self, endless=None):
        """Kỷ lục ở map và độ khó đang chọn. Không nói rõ thì lấy của chế độ đang chơi."""
        endless = self.game.endless if endless is None else endless
        records, tanks = self.game.storage.get_records(self.game.chosen_map, endless)
        record = records[self.game.difficulty]
        level = f"{'vô tận ' if endless else ''}mức {self.game.difficulty}"
        if not record["wave"]:
            return f"Chưa có kỷ lục {level}"
        used = tanks[self.game.difficulty]
        score, wave = f"{record['score']} điểm", f"tới đợt {record['wave']}" + ("" if endless else f"/{len(WAVES)}")
        by_score, by_wave = (TANK_TYPES[used[name]].name for name in ("score", "wave"))
        if not record["score"] or by_score == by_wave:
            return f"Kỷ lục {level}: {score}, {wave} ({by_wave})"
        return f"Kỷ lục {level}: {score} ({by_score}), {wave} ({by_wave})"

    def draw_record(self, screen, center_y):
        """Ngoài menu thì nói rõ là kỷ lục của map nào."""
        text = f"{MAPS[self.game.chosen_map].name}   •   {self.get_record_text()}"
        blit_center(screen, get_text(text, 15, GOLD, bold=False), (CENTER, center_y))

    def prepare(self):
        """Dựng sẵn các thẻ tank và map để mở màn chọn không bị khựng."""
        for card in self.cards + self.map_cards:
            for hovered in (True, False):
                for selected in (True, False):
                    card.get_image(hovered, selected)
        for card in self.cards:
            for skill in card.kind.skills:
                get_tip(skill)
        for kind in ("tank", "sniper", "kamikaze", "boss"):
            get_advice(kind)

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
        if self.overlay and self.overlay.COVERS:
            if state == "START_MENU":
                screen.blit(shared_sprite("menu background", build_background), (0, 0))
            self.draw_overlay(screen)
            return
        if state == "START_MENU":
            screen.blit(shared_sprite("menu background", build_background), (0, 0))
            blit_center(screen, get_title("BANG BANG 2D", 92, TITLE_GOLD), (CENTER, 176))
            blit_center(screen, get_text("Độ khó", 18, (222, 230, 220), bold=False), (CENTER, 290))
            self.draw_record(screen, 371)
            hint = self.get_record_text(endless=True) if self.game.storage.has_won else UNLOCK_HINT
            blit_center(screen, get_text(hint, 14, GOLD if self.game.storage.has_won else (190, 202, 190), bold=False), (CENTER, 519))
            version = get_outlined_text(f"v{VERSION}", 14, (206, 216, 206))
            screen.blit(version, version.get_rect(bottomright=(WIDTH - 12, HEIGHT - 10)))
        elif state == "TANK_SELECT":
            screen.blit(shared_sprite("menu background", build_background), (0, 0))
            screen.blit(shared_sprite("select dim", lambda: build_dim(90)), (0, 0))
            blit_center(screen, get_title("VÔ TẬN: CHỌN TANK VÀ MAP" if self.game.endless else "CHỌN TANK VÀ MAP", 42, TITLE_GOLD), (CENTER, 38))
            if self.game.endless and not self.game.storage.get_records(self.game.chosen_map, True)[0][self.game.difficulty]["wave"]:
                blit_center(screen, get_text(ENDLESS_HINT, 15, GOLD, bold=False), (CENTER, 714)) # Chưa có kỷ lục thì giới thiệu chế độ này
            else:
                self.draw_record(screen, 714)
            blit_center(screen, get_text(SELECT_HINT, 14, (190, 202, 190), bold=False), (CENTER, 742))
        elif state == "COUNTDOWN": # Phía dưới xe, nhường chỗ cho chữ báo đợt ở phía trên
            blit_center(screen, get_title(str(self.game.get_countdown()), 120, TITLE_GOLD), (CENTER, 530))
            blit_center(screen, get_outlined_text("ESC: tạm dừng", 16, WHITE), (CENTER, 612))
        elif state == "UPGRADE":
            if self.game.is_choosing():
                screen.blit(shared_sprite("dim", build_dim), (0, 0))
                blit_center(screen, get_title(f"ĐÃ QUA ĐỢT {self.game.waves.number - 1}", 46, TITLE_GOLD), (CENTER, 128))
                blit_center(screen, get_text("Chọn một nâng cấp: bấm vào thẻ hoặc phím số", 17, (222, 230, 220), bold=False), (CENTER, 184))
        elif state in ("PAUSED", "GAME_OVER", "VICTORY"):
            screen.blit(shared_sprite("dim", build_dim), (0, 0))
            if state == "PAUSED":
                self.draw_panel(screen, 460, 450)
                blit_center(screen, get_title("TẠM DỪNG", 52, TITLE_WHITE), (CENTER, 300))
            else:
                won = state == "VICTORY"
                top = 190 if won else 140 # Thua thì có thêm phần mách nước nên bảng cao hơn
                self.draw_panel(screen, 390, 780 - 2 * top)
                title = get_title("CHIẾN THẮNG!" if won else "GAME OVER", 56, TITLE_GOLD if won else TITLE_RED)
                blit_center(screen, title, (CENTER, top + 66))
                self.draw_result(screen, top + 146)
                if self.game.is_new_record:
                    blit_center(screen, get_title("KỶ LỤC MỚI!", 26, TITLE_GOLD), (CENTER, top + 197))
                else:
                    blit_center(screen, fit(get_text(self.get_record_text(), 15, GOLD, bold=False), 464), (CENTER, top + 197))
                if self.game.has_unlocked:
                    blit_center(screen, get_text("Đã mở khóa chế độ Vô tận ở menu chính!", 16, (140, 236, 150)), (CENTER, 554))
                if not won and self.game.killer:
                    blit_center(screen, get_advice(self.game.killer), (CENTER, 416))
        self.draw_buttons(screen, self.get_screen_buttons())
        for slider in self.sliders.get(state, []):
            active = slider is self._dragging or (not self.overlay and slider.area.collidepoint(pygame.mouse.get_pos()))
            slider.draw(screen, active, self.game.storage.muted)
        if state in OWNED_Y and not (state == "UPGRADE" and not self.game.is_choosing()):
            draw_owned(screen, self.game.player.upgrades, OWNED_Y[state], (-1, -1) if self.overlay else pygame.mouse.get_pos())
        pointed = self.find_skill(pygame.mouse.get_pos())
        if pointed:
            draw_tip(screen, *pointed)
        if self.overlay:
            self.draw_overlay(screen)

    def draw_overlay(self, screen):
        screen.blit(shared_sprite("dim", build_dim), (0, 0))
        self.overlay.draw(screen)
        self.draw_buttons(screen, self.overlay.buttons)

    def draw_buttons(self, screen, buttons):
        hovered = self.find_button(pygame.mouse.get_pos()) # Nút nằm dưới bảng thì không sáng lên
        for button in buttons:
            button.draw(screen, button is hovered, button is hovered and button is self._pressed)

    def draw_panel(self, screen, center_y, height):
        blit_center(screen, rounded_box((500, height), 22, (*PANEL_COLOR[:3], 225), (150, 170, 150, 170)), (CENTER, center_y))

    def get_result(self):
        """Các cột (tên, giá trị, màu) của bảng kết quả. Vô tận thì thêm thời gian sống và số boss."""
        game = self.game
        kills = [("Đã hạ", str(game.enemies_killed), WHITE)]
        if game.endless: # Đồng hồ chỉ chạy lúc đang chơi và đứng lại khi hết ván
            kills = [("Thời gian", format_time(game_clock.get_ticks()), WHITE), ("Địch hạ", str(game.enemies_killed), WHITE),
                     ("Boss hạ", str(game.bosses_killed), WHITE)]
        return [("Điểm", str(game.score), GOLD), ("Tới đợt", game.waves.get_label(), GOLD), *kills, ("Độ khó", game.difficulty, WHITE)]

    def draw_result(self, screen, center_y):
        columns = self.get_result()
        gap = min(112, 480 // len(columns)) # Nhiều cột thì xếp sát lại, số quá dài thì thu nhỏ cho vừa cột
        for i, (label, value, color) in enumerate(columns):
            x = CENTER + (i - (len(columns) - 1) / 2) * gap
            blit_center(screen, fit(get_text(label, 16, (176, 190, 178), bold=False), gap - 8), (x, center_y - 16))
            blit_center(screen, fit(get_text(value, 26 if gap == 112 else 22, color), gap - 8), (x, center_y + 12))


def fit(image, width):
    """Thu nhỏ ảnh chữ cho vừa bề ngang."""
    if image.get_width() <= width:
        return image
    return pygame.transform.smoothscale(image, (width, round(image.get_height() * width / image.get_width())))


def format_time(milliseconds):
    minutes, seconds = divmod(int(milliseconds) // 1000, 60)
    hours, minutes = divmod(minutes, 60)
    return f"{hours}:{minutes:02}:{seconds:02}" if hours else f"{minutes}:{seconds:02}"


def get_advice(kind):
    """Bị loại địch nào hạ và cách đối phó, lấy từ guide.py."""
    def create():
        enemy_class, _, name, _, answer = get_enemy(kind)
        image = rounded_box((460, 116), 12, (0, 0, 0, 95), (150, 170, 150, 110), 1).copy()
        blit_center(image, draw_enemy(enemy_class, 84), (60, 60))
        image.blit(get_text(f"Bị hạ bởi {name}", 17, WHITE), (118, 10))
        image.blit(get_text("Cách đối phó", 14, GOLD), (118, 34))
        draw_lines(image, answer, 14, LIGHT, 118, 54, 330)
        return image
    return shared_sprite(("advice", kind), create)


# ----------------------------------------------------------------------
# Dựng sẵn một lần
# ----------------------------------------------------------------------
def build_dim(alpha=150):
    dim = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    dim.fill((6, 12, 8, alpha))
    return dim


def build_background():
    """Một cảnh trong trận ở Đồng Cỏ (xe, bụi cỏ, đạn, nổ) được làm tối. Dùng đồ vật riêng, không đụng tới ván đấu."""
    def place(tank, body_angle, aim_angle):
        tank.body_angle = body_angle
        tank.angle_rad = math.radians(aim_angle)
        tank.draw_bars = lambda *args: None # Ảnh nền không cần thanh máu
        return tank

    game_map = MAPS[DEFAULT_MAP]
    walls = create_walls(game_map)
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
        fx=fx, player=player, enemies=enemies, map=game_map, walls=walls, tracks=[], items=[], gadgets=[], explosions=[],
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
