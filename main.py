import pygame
import sys
import random
import math
import time
from collections import Counter
import crash
import tutorial
from settings import *
from game_clock import game_clock
from tank import Tank
from enemy import EnemyTank, SniperEnemy, KamikazeEnemy, BossEnemy
from wall import create_walls
from bullet import BlastBullet, HomingBullet, PierceBullet
from item import Item
from bush import create_bushes
from effects import Explosion
from fx import Effects
from audio import Audio
from storage import Storage, get_crash_path, get_save_path
from ai import BotBrain, World
from pathfinding import NavMap
from waves import EndlessWaves, Waves
from maps import DEFAULT_MAP, MAPS
from player_input import FOCUS_LOST, PlayerInput
from game_loop import FixedStep, handle_events, run_steps
from renderer import Renderer
from assets import load_image
from icon import build_icon
from hud import Hud
from tanks import TANK_TYPES
from menu import Menu
from overlays import ENTER_KEYS
from ui import GOLD, HP_COLOR
from upgrades import REPAIR, deal_cards

# Phím chọn độ khó ở menu, theo thứ tự trong DIFFICULTIES
DIFFICULTY_KEYS = [(pygame.K_1, pygame.K_KP1), (pygame.K_2, pygame.K_KP2), (pygame.K_3, pygame.K_KP3)]

# Phím chọn thẻ nâng cấp
CARD_KEYS = [(pygame.K_1 + i, pygame.K_KP1 + i) for i in range(UPGRADE_CARDS)]

# Phím chọn tank, theo thứ tự trong TANKS
TANK_KEYS = [(pygame.K_1 + i, pygame.K_KP1 + i) for i in range(9)]

# Loại xuất hiện nhiều lần thì dễ được chọn hơn. Boss chỉ ra theo WAVES nên không nằm ở đây
ENEMY_TYPES = [EnemyTank, EnemyTank, EnemyTank, SniperEnemy, KamikazeEnemy]

ENEMY_KINDS = {enemy_class.KIND: enemy_class for enemy_class in ENEMY_TYPES + [BossEnemy]}

PICKUP_TEXTS = {"HP": f"+{ITEM_HP_RESTORE} máu", "MP": f"+{ITEM_MP_RESTORE} năng lượng", "STAR": "Bất tử"}

MAP_AREA = pygame.Rect(0, 0, MAP_WIDTH, MAP_HEIGHT)

# Các đợt nổ khi boss chết: (sau bao nhiêu ms, lệch khỏi tâm theo size boss, nổ to không)
BOSS_BLASTS = [(0, -0.2, 0.1, False), (250, 0.3, -0.25, False), (500, -0.35, -0.3, False), (720, 0.15, 0.35, False),
               (940, 0.4, 0.1, False), (1120, -0.3, 0.3, False), (1300, 0, 0, True), (1360, 0.35, -0.35, False),
               (1420, -0.4, 0.35, False)]
WRECK_TIME = 1300 # Xác boss biến mất trong vụ nổ to nhất


class Game:
    """Toàn bộ trạng thái của một phiên chơi: xử lý sự kiện, cập nhật logic và vẽ."""

    def __init__(self, screen, rng=None, storage=None):
        self.screen = screen
        self.storage = storage or Storage() # Không truyền vào thì cài đặt và kỷ lục chỉ nằm trong bộ nhớ
        self.audio = Audio(self.storage)    # Im lặng cho tới khi main() gọi audio.open()
        self.renderer = Renderer(screen)
        self.fx = Effects()
        self.hud = Hud()
        self.menu = Menu(self)
        self.rng = rng or random.Random() # Truyền Random(seed) để ván đấu lặp lại được
        self.difficulty = self.storage.difficulty # Độ khó và tank chọn lần trước
        self.tank = self.storage.tank # Loại tank người chơi đang chọn, xem TANKS trong settings.py

        # 8 ảnh hiệu ứng nổ, to hơn xe tank một chút. Thiếu ảnh nào thì bỏ qua cả hiệu ứng.
        self.explosion_frames = [load_image(f'explosion{i}.png', (EXPLOSION_SIZE, EXPLOSION_SIZE)) for i in range(1, 9)]
        if None in self.explosion_frames:
            self.explosion_frames = None
        self.big_explosion_frames = self.explosion_frames and [
            load_image(f'explosion{i}.png', (BIG_EXPLOSION_SIZE, BIG_EXPLOSION_SIZE)) for i in range(1, 9)]

        self.endless = False # Đang chọn chế độ vô tận. Ván đang chơi thuộc chế độ nào thì xem self.waves
        self.running = True
        self.countdown = 0  # Còn bao nhiêu ms thì trận đấu chạy tiếp (chỉ ở COUNTDOWN)
        self.last_count = None
        self.game_state = "START_MENU" # Mới bật game sẽ ở màn hình chờ
        self.load_map(DEFAULT_MAP)
        self.chosen_map = self.storage.map # Map chọn lần trước, chỉ nạp khi vào trận
        self.reset()

    def load_map(self, name):
        self.chosen_map = name
        self.map = MAPS[name]
        self.walls = create_walls(self.map)
        self.build_nav()
        self.bushes = create_bushes(self.map)

    def reset(self):
        game_clock.reset()
        self.next_spawn_time = ENEMY_SPAWN_INTERVAL
        self.waves = (EndlessWaves if self.endless else Waves)(self.rng)
        self.score = 0
        self.end_time = 0 # Đã hết trận được bao lâu
        self.enemies_spawned = 0
        self.enemies_killed = 0
        self.bosses_killed = 0
        self.damage_taken = Counter() # Loại địch -> lượng máu người chơi đã mất vì nó
        self.player = Tank(*self.map.start, self.tank)
        self.gadgets = []           # Mìn và bẫy đang nằm trên đất
        self.player_bullets = []
        self.enemy_bullets = []
        self.enemies = []
        self.items = []
        self.explosions = []
        self.wreck = None # Boss vừa bị hạ, đang nổ dần
        self.wreck_started = 0
        self.blasts_left = []
        self.tracks = []
        self.fx.clear()
        self.audio.clear()
        self.hud.clear()
        self.cards = None           # Các nâng cấp đang chờ chọn, None khi không phải chọn gì
        self.card_time = 0          # Thẻ đã hiện được bao lâu
        self.is_recorded = False    # Kết quả ván này đã được ghi vào kỷ lục chưa
        self.is_new_record = False
        self.has_unlocked = False   # Ván này vừa mở khóa chế độ vô tận
        self.killer = None          # Loại địch gây ra phát trúng cuối cùng
        self.tutorial = None        # Gợi ý đang hiện, xem tutorial.py. Còn gợi ý thì địch chưa ra

    # --- Chuyển màn hình: phím tắt và nút bấm đều gọi các hàm này ---
    def choose_tank(self, endless=False):
        """Mở màn chọn tank và map cho chế độ thường hoặc vô tận."""
        self.endless = endless
        self.game_state = "TANK_SELECT"
        self.audio.click()

    def choose_endless(self):
        if self.storage.has_won:
            self.choose_tank(endless=True)
        else:
            self.audio.blocked()

    def set_tank(self, name):
        self.tank = name
        self.audio.click()

    def set_map(self, name):
        self.chosen_map = name
        self.audio.click()

    def start(self, practice=False):
        """Vào ván mới. practice: hiện gợi ý kể cả khi đã xem rồi."""
        self.storage.set_tank(self.tank) # Lần sau mở game vẫn chọn sẵn tank và map này
        self.storage.set_map(self.chosen_map)
        if self.chosen_map != self.map.id:
            self.load_map(self.chosen_map)
        self.reset()
        if practice or not self.storage.tutorial_done:
            self.tutorial = tutorial.Tutorial(self.player, bool(self.bushes))
        self.game_state = "PLAYING"
        self.audio.click()

    def ask_practice(self):
        """Nút "Tập lái" trong màn hướng dẫn."""
        if self.game_state == "PAUSED":
            self.menu.ask("Bỏ ván này để tập lái?", "Điểm và đợt đã đạt vẫn được tính vào kỷ lục.", lambda: self.restart(True))
        else:
            self.menu.close_overlay()
            self.start(True)

    def end_tutorial(self):
        """Làm xong hoặc bỏ qua: trả lại đủ năng lượng rồi đợt 1 bắt đầu."""
        self.tutorial = None
        self.storage.finish_tutorial()
        self.player.mp = self.player.max_mp

    def pause(self):
        self.game_state = "PAUSED"
        self.audio.click()

    def resume(self):
        """Đếm ngược 3-2-1 rồi mới chơi tiếp, để kịp đặt tay lên phím. Đang chọn nâng cấp dở thì quay lại chọn."""
        self.game_state = "UPGRADE" if self.cards else "COUNTDOWN"
        self.countdown = RESUME_COUNTDOWN
        self.last_count = None
        self.audio.click()

    def open_cards(self):
        """Hết một đợt vô tận: trận đấu dừng lại cho tới khi chọn xong một nâng cấp."""
        self.cards = deal_cards(self.player.upgrades, self.rng)
        self.card_time = 0
        self.game_state = "UPGRADE"

    def is_choosing(self):
        """Thẻ đã hiện và bấm được. Chờ một chút để người đang bắn dồn dập không chọn nhầm."""
        return self.game_state == "UPGRADE" and self.card_time >= END_SCREEN_DELAY

    def choose_upgrade(self, i):
        if not self.is_choosing() or i >= len(self.cards):
            return
        card, self.cards = self.cards[i], None
        player = self.player
        if card is REPAIR:
            player.hp = min(player.max_hp, player.hp + card.step)
        else:
            player.add_upgrade(card.id)
        self.resume()

    def go_to_menu(self):
        self.record_result()
        self.game_state = "START_MENU"
        self.endless = False
        self.audio.click()

    def ask_leave(self):
        self.menu.ask("Bỏ ván này?", "Điểm và đợt đã đạt vẫn được tính vào kỷ lục.", self.go_to_menu)

    def ask_restart(self):
        self.menu.ask("Chơi lại từ đầu?", "Điểm và đợt đã đạt vẫn được tính vào kỷ lục.", self.restart)

    def restart(self, practice=False):
        """Bỏ ván đang chơi dở để chơi ván mới với cùng tank, map và độ khó."""
        self.tank = self.player.kind.id
        self.record_result()
        self.start(practice)

    def ask_quit(self):
        self.menu.ask("Thoát game?", "Kỷ lục và cài đặt đã được lưu.", self.quit)

    def quit(self):
        self.record_result()
        self.running = False

    def set_difficulty(self, name):
        self.difficulty = name
        self.storage.set_difficulty(name)
        self.audio.click()

    def toggle_mute(self):
        self.audio.toggle_mute()
        self.storage.save()
        self.audio.click()

    def record_result(self):
        """Ghi kết quả ván vừa xong hoặc bị bỏ dở. Mỗi ván chỉ ghi một lần."""
        if self.is_recorded or self.game_state in MENU_STATES:
            return
        self.is_recorded = True
        if self.endless:
            return
        if self.game_state == "VICTORY":
            self.has_unlocked = self.storage.add_win()
        self.is_new_record = self.storage.add_result(self.difficulty, self.score, self.waves.number, self.player.kind.id, self.map.id)

    def describe_match(self):
        """Tình hình lúc xảy ra lỗi, để tác giả dựng lại."""
        return f"Màn hình: {self.game_state}, tank {self.player.kind.id}, mức {self.difficulty}, đợt {self.waves.number}, {len(self.enemies)} địch, map {self.map.name}" + (", vô tận" if self.endless else "")

    def save_before_crash(self):
        """Cố giữ kỷ lục của ván đang chơi. Lỗi thêm ở đây thì bỏ qua để còn báo được lỗi gốc."""
        try:
            self.record_result()
        except Exception as error:
            print(f"Cảnh báo: Không lưu được kỷ lục ({error}).")

    def handle_event(self, event):
        if event.type == pygame.QUIT:
            self.quit()
        elif event.type == pygame.KEYDOWN and event.key == pygame.K_F11:
            pygame.display.toggle_fullscreen()
        elif event.type == pygame.KEYDOWN and event.key == pygame.K_m:
            self.toggle_mute()
        elif event.type in FOCUS_LOST and self.game_state in ("PLAYING", "COUNTDOWN"):
            # Chuyển toàn màn hình (F11) cũng báo mất focus trong chốc lát: hỏi lại xem có mất thật không
            if event.type == pygame.WINDOWMINIMIZED or not pygame.key.get_focused():
                self.pause()
        self.menu.handle_event(event)
        if self.menu.overlay:
            if event.type == pygame.KEYDOWN:
                self.menu.overlay.handle_key(event.key)
            return

        # 1. XỬ LÝ SỰ KIỆN: MÀN HÌNH CHỜ (START MENU)
        if self.game_state == "START_MENU":
            if event.type == pygame.KEYDOWN:
                if event.key in ENTER_KEYS: # Nhấn ENTER để sang màn chọn tank
                    self.choose_tank()
                elif event.key == pygame.K_v:
                    self.choose_endless()
                elif event.key == pygame.K_q or event.key == pygame.K_ESCAPE:
                    self.ask_quit()
                elif event.key == pygame.K_h:
                    self.menu.open_guide()
                for name, keys in zip(DIFFICULTIES, DIFFICULTY_KEYS):
                    if event.key in keys:
                        self.set_difficulty(name)

        # MÀN CHỌN TANK VÀ MAP (TANK_SELECT)
        elif self.game_state == "TANK_SELECT":
            if event.type == pygame.KEYDOWN:
                tanks = list(TANK_TYPES)
                if event.key in ENTER_KEYS:
                    self.start()
                elif event.key == pygame.K_ESCAPE:
                    self.go_to_menu()
                elif event.key in (pygame.K_LEFT, pygame.K_RIGHT):
                    step = 1 if event.key == pygame.K_RIGHT else -1
                    self.set_tank(tanks[(tanks.index(self.tank) + step) % len(tanks)])
                elif event.key in (pygame.K_UP, pygame.K_DOWN):
                    maps, step = list(MAPS), 1 if event.key == pygame.K_DOWN else -1
                    self.set_map(maps[(maps.index(self.chosen_map) + step) % len(maps)])
                for name, keys in zip(tanks, TANK_KEYS):
                    if event.key in keys:
                        self.set_tank(name)

        # 2. XỬ LÝ SỰ KIỆN: KHI ĐANG CHƠI (PLAYING)
        elif self.game_state in ("PLAYING", "COUNTDOWN"):
            # Các phím điều khiển xe do PlayerInput xử lý
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE: # Nhấn ESC để Tạm dừng
                self.pause()
            elif event.type == pygame.KEYDOWN and event.key in ENTER_KEYS and self.tutorial and self.game_state == "PLAYING":
                self.audio.click()
                self.end_tutorial()

        # ĐANG CHỌN NÂNG CẤP (UPGRADE)
        elif self.game_state == "UPGRADE":
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    self.pause()
                for i, keys in enumerate(CARD_KEYS):
                    if event.key in keys:
                        self.choose_upgrade(i)

        # 3. XỬ LÝ SỰ KIỆN: KHI TẠM DỪNG (PAUSED)
        elif self.game_state == "PAUSED":
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE or event.key == pygame.K_c:
                    self.resume() # Trở lại chơi
                elif event.key == pygame.K_q:
                    self.ask_leave()
                elif event.key == pygame.K_r:
                    self.ask_restart()
                elif event.key == pygame.K_h:
                    self.menu.open_guide()

        # 4. XỬ LÝ SỰ KIỆN: KHI GAME OVER HOẶC CHIẾN THẮNG
        elif self.game_state in ["GAME_OVER", "VICTORY"]:
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_q:
                    self.go_to_menu()
                elif event.key == pygame.K_r:
                    self.start()

    def spawn_enemy(self, enemy_class=None):
        """Thêm một địch vào chỗ trống. Không nói rõ loại thì chọn ngẫu nhiên."""
        enemy_class = enemy_class or self.rng.choice(ENEMY_TYPES)
        find_place = self.find_open_spawn if enemy_class is BossEnemy else self.find_spawn_position
        x, y = find_place(enemy_class.SIZE)
        enemy = enemy_class(x, y)
        enemy.strengthen(self.waves.strength)
        self.enemies.append(enemy)
        self.fx.spawned(enemy)
        self.enemies_spawned += 1

    def find_spawn_position(self, size):
        """Tìm chỗ trống nằm trọn trong map, không chạm tường và đủ xa người chơi."""
        half_size = size // 2
        while True:
            x = self.rng.randint(half_size, MAP_WIDTH - half_size)
            y = self.rng.randint(half_size, MAP_HEIGHT - half_size)
            if math.hypot(x - self.player.x, y - self.player.y) < MIN_SPAWN_DISTANCE:
                continue
            rect = pygame.Rect(x - half_size, y - half_size, size, size)
            if not any(rect.colliderect(wall.rect) for wall in self.walls):
                return x, y

    def find_open_spawn(self, size):
        """Chỗ sinh cho xe to: chọn trong các ô mà lưới tìm đường biết chắc là đủ rộng để đi ra."""
        if self.nav.walls is not self.walls:
            self.build_nav()
        grid = self.nav.grid(size)
        distances = {point: math.dist(point, (self.player.x, self.player.y)) for point in map(grid.center, grid.free_list)}
        far = [point for point, distance in distances.items() if distance >= MIN_SPAWN_DISTANCE]
        return self.rng.choice([point for point in far if distances[point] <= BOSS_SPAWN_RANGE] or far)

    def build_nav(self):
        """Dựng sẵn lưới tìm đường cho mọi loại địch để không bị khựng giữa trận."""
        self.nav = NavMap(self.walls)
        for enemy_class in ENEMY_KINDS.values():
            self.nav.grid(enemy_class.SIZE)

    def separate_enemies(self):
        """Đẩy nhẹ các xe địch đang đè lên nhau ra xa."""
        for i, a in enumerate(self.enemies):
            for b in self.enemies[i + 1:]:
                dx, dy = b.x - a.x, b.y - a.y
                distance = math.hypot(dx, dy)
                overlap = (a.size + b.size) / 2 * ENEMY_SPACING - distance
                if overlap <= 0:
                    continue
                # Đẩy hơi lệch sang bên để hai xe đi ngược chiều lách qua nhau thay vì húc nhau mãi
                angle = math.atan2(dy, dx) + math.radians(30)
                force = min(ENEMY_PUSH_SPEED, overlap / 2)
                push_x, push_y = math.cos(angle) * force, math.sin(angle) * force
                # Boss đứng yên, xe kia chịu cả phần đẩy của nó
                if not a.IMMOVABLE:
                    share = 2 if b.IMMOVABLE else 1
                    a.push(-push_x * share, -push_y * share, self.walls)
                if not b.IMMOVABLE:
                    share = 2 if a.IMMOVABLE else 1
                    b.push(push_x * share, push_y * share, self.walls)

    def update(self, command, dt):
        """Cập nhật một khung hình kéo dài dt mili giây. command: lệnh của người chơi."""
        # Vụ nổ vẫn chạy nốt sau khi ván đấu kết thúc, chỉ dừng khi PAUSED
        if self.game_state in ["PLAYING", "GAME_OVER", "VICTORY", "UPGRADE"]:
            self.update_explosions(dt)
            self.fx.update(dt)
        if self.game_state == "UPGRADE":
            self.card_time += dt
        if self.game_state in ["GAME_OVER", "VICTORY"]:
            self.end_time += dt
        if self.game_state == "PLAYING":
            game_clock.tick(dt)
            self.update_playing(command)
            if self.game_state in ["GAME_OVER", "VICTORY"]:
                self.record_result()
        elif self.game_state == "COUNTDOWN":
            self.update_countdown(dt)
        self.audio.update(self, dt)

    def update_countdown(self, dt):
        self.countdown -= dt
        if self.countdown <= 0:
            self.game_state = "PLAYING"
        if self.get_countdown() != self.last_count:
            self.last_count = self.get_countdown()
            self.audio.count(self.last_count)

    def get_countdown(self):
        """Con số đang hiện: 3, 2, 1, hoặc 0 khi đã hết."""
        return max(0, math.ceil(self.countdown / 1000))

    def add_explosion(self, x, y, big=False):
        self.fx.explosion(x, y)
        self.audio.explosion(x, y, self.player, big)
        if self.explosion_frames: # Chỉ tạo nếu load ảnh thành công
            self.explosions.append(Explosion(x, y, self.big_explosion_frames if big else self.explosion_frames))

    def damage_player(self, amount, source_angle=None, source=None):
        """Mọi sát thương lên người chơi đều đi qua đây để khiên và bất tử luôn có tác dụng.

        source_angle: hướng từ xe tới nơi gây sát thương, chỉ để vẽ viền đỏ đúng phía.
        source: loại địch gây ra, để thống kê.
        """
        player = self.player
        if player.hp <= 0:
            return
        if player.is_shielded or player.is_invincible:
            self.audio.blocked()
            return
        amount = math.floor(amount * DIFFICULTIES[self.difficulty]["damage"] * self.waves.strength.damage * player.get_damage_factor() + 0.5)
        self.damage_taken[source] += min(player.hp, amount)
        player.hp = max(0, player.hp - amount)
        self.fx.tank_hit(player)
        self.fx.add_shake(SHAKE_DAMAGE)
        self.fx.hurt(source_angle)
        self.audio.hurt()
        self.fx.damage_number(player, f"-{amount}", (255, 110, 96))
        if player.hp == 0:
            self.killer = source
            self.add_explosion(player.x, player.y)

    def damage_enemy(self, enemy, amount, bullet=None):
        """Mọi sát thương của người chơi lên địch đều đi qua đây. bullet: viên đạn gây ra, để địch biết bị bắn từ đâu."""
        now = game_clock.get_ticks()
        amount = math.floor(amount * self.player.get_power() + 0.5)
        enemy.hp -= amount
        if not enemy.is_concealed(): # Hiện số trên địch đang nấp thì lộ chỗ nấp
            self.fx.damage_number(enemy, str(amount), WHITE)
        self.fx.tank_hit(enemy)
        self.audio.enemy_hit(enemy, self.player)
        if enemy.controller and bullet:
            enemy.controller.on_hit(bullet, now)
        if enemy.hp <= 0:
            if isinstance(enemy, BossEnemy):
                self.bosses_killed += 1
                self.start_finale(enemy, now)
            else:
                self.add_explosion(enemy.x, enemy.y)
            if self.rng.random() < ITEM_DROP_CHANCE:
                item_type = self.rng.choice(["HP", "MP", "STAR"])
                self.items.append(Item(enemy.x, enemy.y, item_type))
            self.enemies.remove(enemy)
            self.score += enemy.SCORE
            self.fx.popup(enemy.x, enemy.y, f"+{enemy.SCORE}", GOLD, 26)
            self.count_kill()
            if self.player.hp > 0:
                self.player.hp = min(self.player.max_hp, self.player.hp + self.player.get_bonus("steal"))

    def blast(self, x, y, radius, damage, bullet=None):
        """Nổ lan: mọi địch có mép thân nằm trong bán kính đều dính, mỗi địch một lần."""
        self.add_explosion(x, y)
        self.fx.ring(x, y, radius, (255, 176, 92))
        for enemy in self.enemies[:]:
            if math.dist((x, y), (enemy.x, enemy.y)) - enemy.size / 2 < radius:
                self.damage_enemy(enemy, damage, bullet)

    def update_ram(self):
        """Đang húc thì mỗi địch trên đường dính một lần và văng ra. Boss mất máu nhưng không nhúc nhích."""
        player = self.player
        for enemy in self.enemies[:]:
            if enemy in player.ram_hits or math.dist((player.x, player.y), (enemy.x, enemy.y)) > (player.size + enemy.size) / 2 + RAM_REACH:
                continue
            player.ram_hits.add(enemy)
            self.audio.ram_hit(enemy, player)
            self.fx.add_shake(SHAKE_EXPLOSION)
            enemy.knock_back(math.atan2(enemy.y - player.y, enemy.x - player.x), RAM_KNOCKBACK)
            self.damage_enemy(enemy, RAM_DAMAGE)

    def add_gadgets(self, placed):
        """Đưa mìn, bẫy vừa đặt vào trận. Quá số mìn cho phép thì bỏ quả cũ nhất."""
        self.gadgets.extend(placed)
        mines = [gadget for gadget in self.gadgets if gadget.KIND == "mine"]
        for mine in mines[:-MAX_MINES]:
            self.gadgets.remove(mine)

    def update_gadgets(self):
        for gadget in self.gadgets[:]:
            if gadget.is_expired():
                self.gadgets.remove(gadget)
            elif gadget.KIND == "mine" and gadget.is_triggered(self.enemies):
                self.gadgets.remove(gadget)
                self.blast(gadget.x, gadget.y, MINE_RADIUS, MINE_DAMAGE)

    def get_slow(self, enemy):
        """Hệ số tốc độ của một địch: 1 là bình thường, nhỏ hơn khi đứng trong bẫy."""
        trapped = any(gadget.KIND == "trap" and gadget.holds(enemy) for gadget in self.gadgets)
        return 1 - min(TRAP_SLOW, enemy.MAX_SLOW) if trapped else 1

    def count_kill(self):
        self.enemies_killed += 1
        self.waves.killed += 1

    def update_explosions(self, dt):
        for explosion in self.explosions[:]:
            explosion.update(dt)
            if explosion.is_finished: # Nếu đã nổ xong 8 frame
                self.explosions.remove(explosion) # Xóa khỏi list để giải phóng memory

    def update_playing(self, command):
        was_warned = self.hud.get_warning()
        self.hud.check_energy(self.player, command.skills)
        if self.hud.get_warning() != was_warned:
            if self.hud.get_warning(): # Giữ phím thì chỉ kêu một lần
                self.audio.no_energy()
        new_bullets = self.player.update(command, self.walls, self.tracks)
        for skill in self.player.used:
            self.audio.skill_used(skill)
            self.fx.skill_used(self.player, skill)
        self.add_gadgets(self.player.take_placed())
        self.player_bullets.extend(new_bullets)
        if new_bullets: # Bắn chùm cũng chỉ chớp lửa một lần
            self.fx.shot(self.player, new_bullets[0])
            self.audio.player_shot(new_bullets, self.player.kind.shot_sound)
        if self.player.is_dashing or self.player.forced_move:
            self.fx.dash_trail(self.player)
        if self.player.is_ramming():
            self.update_ram()
        self.fx.skill_aura(self.player)
        self.update_gadgets()

        for track in self.tracks[:]:
            track.update()
            if track.is_finished:
                self.tracks.remove(track)

        current_time = game_clock.get_ticks()

        if self.tutorial: # Đợt 1 chờ tới khi xong phần gợi ý
            self.waves.break_started = current_time
            self.next_spawn_time = self.waves.break_until = current_time + ENEMY_SPAWN_INTERVAL
        if current_time >= self.next_spawn_time:
            self.next_spawn_time = current_time + WAVE_SPAWN_INTERVAL
            kind = self.waves.take_next(self.enemies, self.waves.get_max_enemies(DIFFICULTIES[self.difficulty]["max_enemies"]))
            if kind:
                self.spawn_enemy(ENEMY_KINDS[kind])

        player_rect = self.player.get_rect()
        self.player.is_hidden = False
        for bush in self.bushes:
            # Thu nhỏ hitbox bụi cỏ lại thật sâu (trừ đi 140 hoặc 160 pixel tùy ảnh của bạn)
            shrunk_bush_rect = bush.rect.inflate(-120, -120)

            # CẬP NHẬT: Bắt buộc TÂM xe tank (player.x, player.y) phải nằm trong hitbox này
            if shrunk_bush_rect.collidepoint(self.player.x, self.player.y):
                self.player.is_hidden = True
                break

        if self.tutorial:
            self.update_tutorial(command.fire and bool(new_bullets))

        if self.nav.walls is not self.walls:
            self.build_nav()
        world = World(self.player, self.walls, self.nav, current_time, pygame.Rect(*self.get_camera(), WIDTH, HEIGHT))

        for enemy in self.enemies[:]:
            enemy.is_hidden = False
            for bush in self.bushes:
                shrunk_bush_rect = bush.rect.inflate(-160, -160)

                # Kẻ địch cũng phải có tâm xe nằm trong bụi cỏ mới tàng hình
                if shrunk_bush_rect.collidepoint(enemy.x, enemy.y):
                    enemy.is_hidden = True
                    break

            if enemy.controller is None:
                difficulty = DIFFICULTIES[self.difficulty]
                enemy.controller = BotBrain(enemy, self.rng, difficulty)
                enemy.shoot_delay = difficulty["shoot_cooldown"] * self.waves.strength.pace
            enemy.slow = self.get_slow(enemy)
            enemy_command = enemy.controller.think(world)
            new_bullets = enemy.update(enemy_command, self.walls, self.tracks)
            enemy.slide(self.walls)
            self.enemy_bullets.extend(new_bullets)
            if new_bullets:
                self.fx.shot(enemy, new_bullets[0])
                self.audio.enemy_shot(enemy, self.player)

            if isinstance(enemy, KamikazeEnemy):
                dist_to_player = math.hypot(self.player.x - enemy.x, self.player.y - enemy.y)
                if dist_to_player < (self.player.size // 2) + (enemy.size // 2):
                    # Tự nổ: tính là đã hạ nhưng không cộng điểm
                    self.add_explosion(enemy.x, enemy.y)
                    self.damage_player(KAMIKAZE_DAMAGE, math.atan2(enemy.y - self.player.y, enemy.x - self.player.x), enemy.KIND)
                    self.enemies.remove(enemy)
                    self.count_kill()
            elif isinstance(enemy, BossEnemy):
                self.update_boss(enemy)

        self.separate_enemies()

        for bullet in self.player_bullets[:]:
            if isinstance(bullet, HomingBullet):
                bullet.move_homing(self.enemies)
            else:
                bullet.move()

            hit_something = False
            for enemy in self.enemies[:]:
                distance = math.hypot(bullet.x - enemy.x, bullet.y - enemy.y)
                if distance < (enemy.size // 2) + bullet.radius:
                    if isinstance(bullet, PierceBullet):
                        if enemy not in bullet.already_hit:
                            bullet.already_hit.add(enemy)
                            self.damage_enemy(enemy, bullet.damage, bullet)
                        continue # Bay xuyên qua, có thể trúng tiếp địch khác
                    hit_something = True
                    if isinstance(bullet, BlastBullet):
                        self.blast(bullet.x, bullet.y, BLAST_RADIUS, bullet.damage, bullet)
                    else:
                        self.damage_enemy(enemy, bullet.damage, bullet)
                    break

            if hit_something:
                self.player_bullets.remove(bullet)
            elif bullet.is_blocked(self.walls):
                self.fx.wall_hit(bullet, self.walls)
                self.audio.wall_hit(bullet, self.player)
                self.player_bullets.remove(bullet)
                if isinstance(bullet, BlastBullet) and MAP_AREA.collidepoint(bullet.x, bullet.y):
                    self.blast(bullet.x, bullet.y, BLAST_RADIUS, bullet.damage, bullet)

        for item in self.items[:]:
            if current_time - item.spawn_time > item.lifespan:
                self.items.remove(item)
            else:
                item_rect = pygame.Rect(item.x - item.size//2, item.y - item.size//2, item.size, item.size)
                if self.player.hp > 0 and player_rect.colliderect(item_rect):
                    if item.item_type == "HP":
                        self.player.hp = min(self.player.max_hp, self.player.hp + ITEM_HP_RESTORE)
                    elif item.item_type == "MP":
                        self.player.mp = min(self.player.max_mp, self.player.mp + ITEM_MP_RESTORE)
                    elif item.item_type == "STAR":
                        self.player.is_invincible = True
                        self.player.invincible_start_time = current_time
                    self.items.remove(item)
                    self.fx.pickup(item.x, item.y, PICKUP_TEXTS[item.item_type], item.get_color())
                    self.audio.pickup(item.item_type)

        for bullet in self.enemy_bullets[:]:
            bullet.move()
            hit_something = False

            distance = math.hypot(bullet.x - self.player.x, bullet.y - self.player.y)
            if distance < (self.player.size // 2) + bullet.radius:
                hit_something = True
                self.damage_player(bullet.DAMAGE, math.atan2(-bullet.dy, -bullet.dx), bullet.shooter)

            if hit_something:
                self.enemy_bullets.remove(bullet)
            elif bullet.is_blocked(self.walls):
                self.fx.wall_hit(bullet, self.walls)
                self.audio.wall_hit(bullet, self.player)
                self.enemy_bullets.remove(bullet)

        self.hud.update(self.player)
        self.audio.update_warnings(self)

        # Xét thắng thua một lần ở cuối khung hình: hết máu luôn là thua
        if self.player.hp <= 0:
            self.game_state = "GAME_OVER"
        elif self.wreck:
            self.update_finale(current_time)
        elif self.waves.is_cleared(self.enemies):
            self.finish_wave(current_time)

    def update_tutorial(self, has_fired):
        for _ in self.tutorial.update(self.player, has_fired):
            self.audio.pickup("STAR")
        if self.tutorial.is_finished:
            self.end_tutorial()

    def update_boss(self, boss):
        """Những gì boss gây ra ngoài việc đi và bắn: rung lúc ra mắt, bốc khói, gọi Kamikaze."""
        if boss.is_intro():
            self.fx.add_shake(SHAKE_BOSS_INTRO)
        if boss.is_raging():
            self.fx.smoke(boss)
        for _ in range(boss.take_summons()):
            self.spawn_enemy(KamikazeEnemy)
            self.waves.total += 1

    def start_finale(self, boss, now):
        self.wreck, self.wreck_started = boss, now
        self.blasts_left = list(BOSS_BLASTS)

    def update_finale(self, now):
        """Boss nổ nhiều đợt rồi mới thắng. Gọi sau khi xét hết máu nên chết cùng lúc với boss vẫn là thua."""
        self.enemy_bullets.clear() # Không còn gì hại được người chơi nữa
        for enemy in self.enemies:
            self.add_explosion(enemy.x, enemy.y)
            self.count_kill()
        self.enemies.clear()

        elapsed = now - self.wreck_started
        while self.blasts_left and elapsed >= self.blasts_left[0][0]:
            _, x, y, big = self.blasts_left.pop(0)
            self.add_explosion(self.wreck.x + x * BOSS_SIZE, self.wreck.y + y * BOSS_SIZE, big)
            if big:
                self.fx.add_shake(SHAKE_BOSS_DEATH)
        if elapsed >= BOSS_DEATH_TIME:
            if self.waves.is_last:
                self.game_state = "VICTORY"
            else: # Vô tận: boss chỉ là hết một đợt
                self.wreck = None
                self.finish_wave(now)

    def get_boss(self):
        return next((enemy for enemy in self.enemies if isinstance(enemy, BossEnemy)), None)

    def get_visible_wreck(self):
        """Xác boss, còn nằm đó cho tới vụ nổ to nhất."""
        if self.wreck and game_clock.get_ticks() - self.wreck_started < WRECK_TIME:
            return self.wreck
        return None

    def finish_wave(self, now):
        """Hạ hết địch của một đợt: thắng nếu là đợt cuối, không thì hồi sức và nghỉ."""
        if self.waves.is_last:
            self.game_state = "VICTORY"
            return
        self.waves.start_next(now)
        self.audio.wave_cleared()
        self.next_spawn_time = self.waves.break_until
        self.enemy_bullets.clear()
        player = self.player
        healed = min(self.waves.get_heal(player), player.max_hp - player.hp)
        player.hp += healed
        player.mp = player.max_mp
        if healed > 0:
            self.fx.pickup(player.x, player.y, f"+{math.ceil(healed)} máu", HP_COLOR, below=True)
        if self.waves.HAS_UPGRADES:
            self.open_cards()

    def get_camera(self):
        """Góc trên bên trái của khung nhìn, được phép ra ngoài map một đoạn bằng lề camera.

        Renderer và chuột đều dùng đúng giá trị này. Đây là chỗ duy nhất giới hạn camera.
        """
        camera_x = max(-CAMERA_MARGIN_X, min(self.player.x - WIDTH // 2, MAP_WIDTH - WIDTH + CAMERA_MARGIN_X))
        camera_y = max(-CAMERA_MARGIN_TOP, min(self.player.y - HEIGHT // 2, MAP_HEIGHT - HEIGHT + CAMERA_MARGIN_BOTTOM))
        return camera_x, camera_y

    def draw(self):
        if self.game_state not in MENU_STATES:
            self.renderer.draw(self)
            if self.game_state in ["PLAYING", "PAUSED", "COUNTDOWN", "UPGRADE"]:
                self.hud.draw(self.screen, self)
        self.menu.draw(self.screen) # Menu chính, hoặc bảng tạm dừng / thắng thua đè lên trận đấu

        playing = self.game_state in ("PLAYING", "COUNTDOWN") # Đếm ngược thì ngắm sẵn được
        pygame.mouse.set_visible(not playing)
        if playing:
            self.hud.draw_crosshair(self.screen, pygame.mouse.get_pos())


def main():
    try:
        run()
    except Exception as error:
        pygame.quit() # Đóng cửa sổ trước, không thì bản toàn màn hình che mất hộp thông báo
        crash.report(error, get_crash_path(), getattr(error, "match_details", ""))
        sys.exit(1)
    pygame.quit()
    sys.exit()


def run():
    # Phải đặt trước pygame.init(): bộ đệm nhỏ để tiếng bắn không bị trễ
    pygame.mixer.pre_init(44100, -16, 2, AUDIO_BUFFER, allowedchanges=0)
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT), pygame.SCALED) # SCALED: F11 phóng to đúng tỉ lệ, chuột tự đổi tọa độ
    pygame.display.set_icon(build_icon()) # Sau set_mode: nạp ảnh cần có cửa sổ
    pygame.display.set_caption("Bang Bang 2D")

    game = Game(screen, storage=Storage(get_save_path()))
    game.audio.open()
    game.renderer.prepare(game.map, game.walls)
    game.menu.prepare()
    tutorial.prepare()
    try:
        play(game)
    except Exception as error:
        error.match_details = game.describe_match()
        game.save_before_crash()
        raise


def play(game):
    """Vòng lặp chính."""
    player_input = PlayerInput()
    stepper, last = FixedStep(), time.perf_counter()
    while game.running:
        handle_events(game, player_input, pygame.event.get())
        now = time.perf_counter()
        run_steps(game, player_input, stepper, (now - last) * 1000)
        last = now
        game.draw()
        pygame.display.flip()
        # Nghỉ tới đúng lúc có bước kế tiếp: giữa hai bước không có gì mới để vẽ
        pygame.time.wait(stepper.get_wait((time.perf_counter() - now) * 1000))


if __name__ == "__main__":
    main()
