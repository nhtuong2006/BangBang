import pygame
import sys
import random
import math
from settings import *
from game_clock import game_clock
from tank import Tank
from enemy import EnemyTank, SniperEnemy, KamikazeEnemy
from wall import Wall, arrange_bricks
from bullet import Bullet, HomingBullet, SniperBullet
from item import Item
from bush import Bush
from effects import Explosion
from ai import BotBrain, World
from pathfinding import NavMap
from player_input import PlayerInput
from assets import load_image

# Phím chọn độ khó ở menu, theo thứ tự trong DIFFICULTIES
DIFFICULTY_KEYS = [(pygame.K_1, pygame.K_KP1), (pygame.K_2, pygame.K_KP2), (pygame.K_3, pygame.K_KP3)]

# Loại xuất hiện nhiều lần thì dễ được chọn hơn
ENEMY_TYPES = [EnemyTank, EnemyTank, EnemyTank, SniperEnemy, KamikazeEnemy]

BUSH_IMAGES = ['bush1.png', 'bush2.png', 'bush3.png']


def create_walls():
    walls = [
        Wall(1000, 800, 400, 80), Wall(1180, 600, 80, 400), Wall(200, 200, 400, 80),
        Wall(200, 200, 80, 300), Wall(400, 500, 200, 80), Wall(1800, 200, 400, 80),
        Wall(2160, 200, 80, 300), Wall(1600, 400, 80, 200), Wall(200, 1200, 80, 400),
        Wall(200, 1600, 400, 80), Wall(600, 1300, 300, 80), Wall(2000, 1200, 80, 400),
        Wall(1800, 1600, 400, 80), Wall(1500, 1400, 80, 200), Wall(800, 300, 200, 80),
        Wall(1400, 600, 80, 200), Wall(800, 1100, 80, 200), Wall(1400, 1000, 300, 80),
    ]
    for wall, bricks in zip(walls, arrange_bricks([wall.rect for wall in walls])):
        wall.build_image(bricks)
    return walls


def create_bushes():
    return [
        Bush(400, 300, 256, 256, random.choice(BUSH_IMAGES)),
        Bush(1600, 800, 256, 256, random.choice(BUSH_IMAGES)),
        Bush(800, 1400, 256, 256, random.choice(BUSH_IMAGES)),
        Bush(1800, 400, 200, 200, random.choice(BUSH_IMAGES)),
        Bush(1000, 300, 200, 200, random.choice(BUSH_IMAGES))
    ]


class Game:
    """Toàn bộ trạng thái của một phiên chơi: xử lý sự kiện, cập nhật logic và vẽ."""

    def __init__(self, screen, rng=None):
        self.screen = screen
        self.rng = rng or random.Random() # Truyền Random(seed) để ván đấu lặp lại được
        self.difficulty = DEFAULT_DIFFICULTY
        self.font = pygame.font.SysFont('tahoma', 36)
        self.large_font = pygame.font.SysFont('tahoma', 80, bold=True)
        self.small_font = pygame.font.SysFont('tahoma', 24)
        self.tiny_font = pygame.font.SysFont('tahoma', 14, bold=True)
        self.title_font = pygame.font.SysFont('tahoma', 100, bold=True) # Font siêu to cho tên game

        # 8 ảnh hiệu ứng nổ, to hơn xe tank một chút. Thiếu ảnh nào thì bỏ qua cả hiệu ứng.
        self.explosion_frames = [load_image(f'explosion{i}.png', (100, 100)) for i in range(1, 9)]
        if None in self.explosion_frames:
            self.explosion_frames = None

        # Ảnh nền không trong suốt nên dùng convert() để tối ưu FPS
        self.ground_tile = load_image('ground_tile.png', alpha=False)

        self.running = True
        self.game_state = "START_MENU" # Mới bật game sẽ ở màn hình chờ
        self.walls = create_walls()
        self.build_nav()
        self.bushes = create_bushes()
        self.reset()

    def reset(self):
        game_clock.reset()
        self.next_spawn_time = ENEMY_SPAWN_INTERVAL
        self.score = 0
        self.enemies_spawned = 0
        self.enemies_killed = 0
        self.player = Tank(1000, 1000)
        self.player_bullets = []
        self.enemy_bullets = []
        self.enemies = []
        self.items = []
        self.explosions = []
        self.tracks = []

    def handle_event(self, event):
        if event.type == pygame.QUIT:
            self.running = False

        # 1. XỬ LÝ SỰ KIỆN: MÀN HÌNH CHỜ (START MENU)
        if self.game_state == "START_MENU":
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_RETURN: # Nhấn ENTER để vào chơi
                    self.reset()
                    self.game_state = "PLAYING"
                elif event.key == pygame.K_q or event.key == pygame.K_ESCAPE:
                    self.running = False
                for name, keys in zip(DIFFICULTIES, DIFFICULTY_KEYS):
                    if event.key in keys:
                        self.difficulty = name

        # 2. XỬ LÝ SỰ KIỆN: KHI ĐANG CHƠI (PLAYING)
        elif self.game_state == "PLAYING":
            # Các phím điều khiển xe do PlayerInput xử lý
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE: # Nhấn ESC để Tạm dừng
                self.game_state = "PAUSED"

        # 3. XỬ LÝ SỰ KIỆN: KHI TẠM DỪNG (PAUSED)
        elif self.game_state == "PAUSED":
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE or event.key == pygame.K_c:
                    self.game_state = "PLAYING" # Trở lại chơi
                elif event.key == pygame.K_q:
                    self.game_state = "START_MENU" # Thoát ra Menu chính

        # 4. XỬ LÝ SỰ KIỆN: KHI GAME OVER HOẶC CHIẾN THẮNG
        elif self.game_state in ["GAME_OVER", "VICTORY"]:
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_q:
                    self.game_state = "START_MENU" # Đổi lại thành ra Menu chính thay vì thoát hẳn
                elif event.key == pygame.K_r:
                    self.reset()
                    self.game_state = "PLAYING"

    def spawn_enemy(self):
        # Chọn loại trước vì mỗi loại có kích thước khác nhau
        selected_enemy_class = self.rng.choice(ENEMY_TYPES)
        x, y = self.find_spawn_position(selected_enemy_class.SIZE)
        self.enemies.append(selected_enemy_class(x, y))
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

    def build_nav(self):
        """Dựng sẵn lưới tìm đường cho mọi loại địch để không bị khựng giữa trận."""
        self.nav = NavMap(self.walls)
        for enemy_class in set(ENEMY_TYPES):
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
                a.push(-push_x, -push_y, self.walls)
                b.push(push_x, push_y, self.walls)

    def update(self, command, dt):
        """Cập nhật một khung hình kéo dài dt mili giây. command: lệnh của người chơi."""
        # Vụ nổ vẫn chạy nốt sau khi ván đấu kết thúc, chỉ dừng khi PAUSED
        if self.game_state in ["PLAYING", "GAME_OVER", "VICTORY"]:
            self.update_explosions(dt)
        if self.game_state == "PLAYING":
            game_clock.tick(dt)
            self.update_playing(command)

    def add_explosion(self, x, y):
        if self.explosion_frames: # Chỉ tạo nếu load ảnh thành công
            self.explosions.append(Explosion(x, y, self.explosion_frames))

    def damage_player(self, amount):
        """Mọi sát thương lên người chơi đều đi qua đây để khiên và bất tử luôn có tác dụng."""
        player = self.player
        if player.hp <= 0 or player.is_shielded or player.is_invincible:
            return
        player.hp = max(0, player.hp - amount)
        if player.hp == 0:
            self.add_explosion(player.x, player.y)

    def update_explosions(self, dt):
        for explosion in self.explosions[:]:
            explosion.update(dt)
            if explosion.is_finished: # Nếu đã nổ xong 8 frame
                self.explosions.remove(explosion) # Xóa khỏi list để giải phóng memory

    def update_playing(self, command):
        self.player_bullets.extend(self.player.update(command, self.walls, self.tracks))

        for track in self.tracks[:]:
            track.update()
            if track.is_finished:
                self.tracks.remove(track)

        current_time = game_clock.get_ticks()

        if current_time >= self.next_spawn_time:
            self.next_spawn_time = current_time + ENEMY_SPAWN_INTERVAL
            if self.enemies_spawned < TOTAL_ENEMIES and len(self.enemies) < MAX_ENEMIES_ON_MAP:
                self.spawn_enemy()

        player_rect = self.player.get_rect()
        self.player.is_hidden = False
        for bush in self.bushes:
            # Thu nhỏ hitbox bụi cỏ lại thật sâu (trừ đi 140 hoặc 160 pixel tùy ảnh của bạn)
            shrunk_bush_rect = bush.rect.inflate(-120, -120)

            # CẬP NHẬT: Bắt buộc TÂM xe tank (player.x, player.y) phải nằm trong hitbox này
            if shrunk_bush_rect.collidepoint(self.player.x, self.player.y):
                self.player.is_hidden = True
                break

        if self.nav.walls is not self.walls:
            self.build_nav()
        world = World(self.player, self.walls, self.nav, current_time)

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
                enemy.shoot_delay = difficulty["shoot_cooldown"]
            enemy_command = enemy.controller.think(world)
            self.enemy_bullets.extend(enemy.update(enemy_command, self.walls, self.tracks))

            if isinstance(enemy, KamikazeEnemy):
                dist_to_player = math.hypot(self.player.x - enemy.x, self.player.y - enemy.y)
                if dist_to_player < (self.player.size // 2) + (enemy.size // 2):
                    # Tự nổ: tính là đã hạ nhưng không cộng điểm
                    self.add_explosion(enemy.x, enemy.y)
                    self.damage_player(KAMIKAZE_DAMAGE)
                    self.enemies.remove(enemy)
                    self.enemies_killed += 1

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
                    enemy.hp -= PLAYER_BULLET_DAMAGE
                    hit_something = True
                    if enemy.controller:
                        enemy.controller.on_hit(bullet, current_time)
                    if enemy.hp <= 0:
                        self.add_explosion(enemy.x, enemy.y)
                        if self.rng.random() < ITEM_DROP_CHANCE:
                            item_type = self.rng.choice(["HP", "MP", "STAR"])
                            self.items.append(Item(enemy.x, enemy.y, item_type))
                        self.enemies.remove(enemy)
                        self.score += SCORE_PER_KILL
                        self.enemies_killed += 1
                    break

            if hit_something or bullet.is_blocked(self.walls):
                self.player_bullets.remove(bullet)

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

        for bullet in self.enemy_bullets[:]:
            bullet.move()
            hit_something = False

            distance = math.hypot(bullet.x - self.player.x, bullet.y - self.player.y)
            if distance < (self.player.size // 2) + bullet.radius:
                hit_something = True
                if isinstance(bullet, SniperBullet):
                    self.damage_player(SNIPER_BULLET_DAMAGE)
                else:
                    self.damage_player(ENEMY_BULLET_DAMAGE)

            if hit_something or bullet.is_blocked(self.walls):
                self.enemy_bullets.remove(bullet)

        # Xét thắng thua một lần ở cuối khung hình: hết máu luôn là thua
        if self.player.hp <= 0:
            self.game_state = "GAME_OVER"
        elif self.enemies_killed >= TOTAL_ENEMIES:
            self.game_state = "VICTORY"

    def get_camera(self):
        """Tọa độ góc trên bên trái của khung nhìn, luôn nằm trong map."""
        camera_x = max(0, min(self.player.x - WIDTH // 2, MAP_WIDTH - WIDTH))
        camera_y = max(0, min(self.player.y - HEIGHT // 2, MAP_HEIGHT - HEIGHT))
        return camera_x, camera_y

    def draw(self):
        screen = self.screen
        if self.game_state == "START_MENU":
            # Vẽ màn hình Menu chính
            screen.fill((30, 40, 50)) # Nền màu xanh đen mờ ảo
            title_text = self.title_font.render("BANG BANG 2D", True, YELLOW)
            title_rect = title_text.get_rect(center=(WIDTH // 2, HEIGHT // 3))
            screen.blit(title_text, title_rect)

            start_text = self.font.render("Nhấn [ENTER] để Bắt đầu", True, WHITE)
            start_rect = start_text.get_rect(center=(WIDTH // 2, HEIGHT // 2 + 50))
            screen.blit(start_text, start_rect)

            quit_text = self.small_font.render("Nhấn [ESC] hoặc [Q] để Thoát", True, GRAY)
            quit_rect = quit_text.get_rect(center=(WIDTH // 2, HEIGHT // 2 + 100))
            screen.blit(quit_text, quit_rect)

            # Ba mức độ khó nằm ngang, mức đang chọn được tô vàng và đóng khung
            for i, name in enumerate(DIFFICULTIES):
                selected = name == self.difficulty
                text = self.small_font.render(f"[{i + 1}] {name}", True, YELLOW if selected else GRAY)
                rect = text.get_rect(center=(WIDTH // 2 + (i - 1) * 140, HEIGHT // 2 + 170))
                screen.blit(text, rect)
                if selected:
                    pygame.draw.rect(screen, YELLOW, rect.inflate(24, 14), 2)

        else:
            # Nếu đang ở các trạng thái khác (PLAYING, PAUSED, GAME_OVER), vẽ thế giới game làm nền
            camera_x, camera_y = self.get_camera()

            # ==========================================
            # CẬP NHẬT MỚI: VẼ MẶT ĐẤT LÓT GẠCH
            # ==========================================
            if self.ground_tile:
                bg_tile_w, bg_tile_h = self.ground_tile.get_size()
                # Tính toán vị trí bắt đầu lát gạch sao cho nó trượt theo camera
                start_x = - (camera_x % bg_tile_w)
                start_y = - (camera_y % bg_tile_h)

                # Lát gạch cho toàn bộ màn hình hiển thị
                for x in range(int(start_x), WIDTH, bg_tile_w):
                    for y in range(int(start_y), HEIGHT, bg_tile_h):
                        screen.blit(self.ground_tile, (x, y))
            else:
                # Code vẽ nền xám kẻ ô dự phòng (nếu không có ảnh ground_tile.png)
                screen.fill((210, 230, 240))
                grid_size = 60
                start_x = - (camera_x % grid_size)
                start_y = - (camera_y % grid_size)
                for x in range(int(start_x), WIDTH, grid_size):
                    pygame.draw.line(screen, (180, 200, 210), (x, 0), (x, HEIGHT), 2)
                for y in range(int(start_y), HEIGHT, grid_size):
                    pygame.draw.line(screen, (180, 200, 210), (0, y), (WIDTH, y), 2)

            # ==========================================
            # VẼ CÁC VẬT THỂ (Thứ tự từ dưới đất lên trên cao)
            # ==========================================
            for track in self.tracks:
                track.draw(screen, camera_x, camera_y)
            for wall in self.walls: wall.draw(screen, camera_x, camera_y)
            for bush in self.bushes: bush.draw(screen, camera_x, camera_y)
            for item in self.items: item.draw(screen, camera_x, camera_y)
            for enemy in self.enemies: enemy.draw_warning(screen, camera_x, camera_y, self.walls)
            for enemy in self.enemies: enemy.draw(screen, camera_x, camera_y)

            if self.player.hp > 0: self.player.draw(screen, camera_x, camera_y)

            for bullet in self.player_bullets: bullet.draw(screen, camera_x, camera_y)
            for bullet in self.enemy_bullets: bullet.draw(screen, camera_x, camera_y)
            for explosion in self.explosions:
                explosion.draw(screen, camera_x, camera_y)

            # Vẽ điểm và số địch (chỉ hiện khi PLAYING hoặc PAUSED)
            if self.game_state in ["PLAYING", "PAUSED"]:
                score_text = self.font.render(f"Điểm: {self.score}", True, BLACK)
                screen.blit(score_text, (10, 10))
                enemies_left = TOTAL_ENEMIES - self.enemies_killed
                enemy_text = self.font.render(f"Địch còn: {enemies_left}", True, RED)
                screen.blit(enemy_text, (WIDTH - 200, 10))

            # Vẽ thanh kỹ năng (chỉ hiện khi đang sống)
            if self.game_state in ["PLAYING", "PAUSED"] and self.player.hp > 0:
                current_time = game_clock.get_ticks()
                skills_ui = [
                    {"name": "LƯỚT", "key": "SPACE", "last_time": self.player.last_dash_time, "cooldown": self.player.dash_cooldown, "color": YELLOW},
                    {"name": "KHIÊN", "key": "E", "last_time": self.player.last_shield_time, "cooldown": self.player.shield_cooldown, "color": (255, 255, 255)},
                    {"name": "CHÙM", "key": "Q", "last_time": self.player.last_spread_time, "cooldown": self.player.spread_cooldown, "color": (255, 165, 0)},
                    {"name": "ĐUỔI", "key": "CH.PHẢI", "last_time": self.player.last_homing_time, "cooldown": self.player.homing_cooldown, "color": (255, 0, 255)}
                ]

                skill_box_size = 60
                gap = 15
                total_width = (4 * skill_box_size) + (3 * gap)
                start_x = (WIDTH - total_width) // 2
                start_y = HEIGHT - skill_box_size - 20

                for i, skill in enumerate(skills_ui):
                    box_x = start_x + i * (skill_box_size + gap)
                    box_rect = pygame.Rect(box_x, start_y, skill_box_size, skill_box_size)
                    pygame.draw.rect(screen, (50, 50, 50), box_rect)
                    pygame.draw.rect(screen, skill["color"], box_rect, 2)

                    key_text = self.tiny_font.render(skill["key"], True, (200, 200, 200))
                    screen.blit(key_text, (box_x + 5, start_y + 5))
                    name_text = self.tiny_font.render(skill["name"], True, skill["color"])
                    screen.blit(name_text, (box_x + 5, start_y + 40))

                    time_passed = current_time - skill["last_time"]
                    if time_passed < skill["cooldown"]:
                        remaining_time = skill["cooldown"] - time_passed
                        ratio = remaining_time / skill["cooldown"]
                        overlay_height = int(skill_box_size * ratio)
                        overlay = pygame.Surface((skill_box_size, overlay_height))
                        overlay.set_alpha(180)
                        overlay.fill((0, 0, 0))
                        screen.blit(overlay, (box_x, start_y + skill_box_size - overlay_height))
                        seconds_left = f"{remaining_time / 1000:.1f}"
                        cd_text = self.font.render(seconds_left, True, RED)
                        cd_rect = cd_text.get_rect(center=box_rect.center)
                        screen.blit(cd_text, cd_rect)

            # ==========================================
            # VẼ LỚP PHỦ MENU CHỒNG LÊN TRÊN CÙNG
            # ==========================================
            if self.game_state == "PAUSED":
                overlay = pygame.Surface((WIDTH, HEIGHT))
                overlay.set_alpha(150)
                overlay.fill(BLACK)
                screen.blit(overlay, (0, 0))

                pause_text = self.large_font.render("TẠM DỪNG", True, WHITE)
                pause_rect = pause_text.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 50))
                screen.blit(pause_text, pause_rect)

                instruction_text = self.small_font.render("Nhấn [ESC] để Tiếp tục  |  Nhấn [Q] về Menu", True, (255, 255, 255))
                instruction_rect = instruction_text.get_rect(center=(WIDTH // 2, HEIGHT // 2 + 50))
                screen.blit(instruction_text, instruction_rect)

            elif self.game_state in ["GAME_OVER", "VICTORY"]:
                overlay = pygame.Surface((WIDTH, HEIGHT))
                overlay.set_alpha(150)
                overlay.fill(BLACK)
                screen.blit(overlay, (0, 0))

                if self.game_state == "GAME_OVER":
                    main_text = self.large_font.render("GAME OVER", True, RED)
                else:
                    main_text = self.large_font.render("CHIẾN THẮNG!", True, YELLOW)

                main_rect = main_text.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 50))
                screen.blit(main_text, main_rect)

                instruction_text = self.small_font.render("Nhấn [R] để Chơi lại  |  Nhấn [Q] về Menu", True, (255, 255, 255))
                instruction_rect = instruction_text.get_rect(center=(WIDTH // 2, HEIGHT // 2 + 50))
                screen.blit(instruction_text, instruction_rect)


def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Game Bắn Tank 2D - Menu & Luồng Game")
    clock = pygame.time.Clock()

    game = Game(screen)
    player_input = PlayerInput()
    dt = 0
    while game.running:
        for event in pygame.event.get():
            game.handle_event(event)
            if game.game_state == "PLAYING":
                player_input.handle_event(event)
        game.update(player_input.get_command(game.player, game.get_camera()), dt)
        game.draw()
        pygame.display.flip()
        # Chặn trên để kéo cửa sổ (vòng lặp bị treo) không làm thời gian game nhảy vọt
        dt = min(clock.tick(FPS), MAX_FRAME_TIME)

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()
