import pygame
import sys
import random
import math
from settings import *
from tank import Tank
from enemy import EnemyTank, SniperEnemy, KamikazeEnemy
from wall import Wall
from bullet import Bullet, HomingBullet, SniperBullet
from item import Item
from bush import Bush
import random

pygame.init()
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Game Bắn Tank 2D - Menu & Luồng Game")
clock = pygame.time.Clock()

font = pygame.font.SysFont('tahoma', 36)
large_font = pygame.font.SysFont('tahoma', 80, bold=True)
small_font = pygame.font.SysFont('tahoma', 24)
tiny_font = pygame.font.SysFont('tahoma', 14, bold=True)
title_font = pygame.font.SysFont('tahoma', 100, bold=True) # Font siêu to cho tên game

# ==========================================
# CẬP NHẬT MỚI: TẢI 8 FRAMES ẢNH NỔ TUNG
# ==========================================
explosion_frames = []
try:
    for i in range(1, 9): # Giả sử tên file là explosion1.png -> explosion8.png
        img = pygame.image.load(f'explosion{i}.png').convert_alpha()
        # Ép kích thước hiệu ứng nổ to hơn xe tank một chút cho "đã"
        scaled_img = pygame.transform.scale(img, (100, 100)) # Giả sử size tank hiện tại khoảng 60-80
        explosion_frames.append(scaled_img)
    print("Nạp 8 ảnh hiệu ứng nổ thành công.")
except FileNotFoundError:
    print("Cảnh báo: Không tìm thấy 8 ảnh nổ (explosion1.png...explosion8.png). Hiệu ứng sẽ bị bỏ qua.")
    explosion_frames = None # Nếu lỗi, đặt là None để tránh lỗi code sau này

# ==========================================
# CẬP NHẬT: TẢI ẢNH MẶT ĐẤT
# ==========================================
using_bg_sprite = False
try:
    # Dùng convert() thay vì convert_alpha() cho ảnh nền để tối ưu FPS vì nó không có nền trong suốt
    ground_tile = pygame.image.load('ground_tile.png').convert() 
    bg_tile_w = ground_tile.get_width()
    bg_tile_h = ground_tile.get_height()
    using_bg_sprite = True
    print("Nạp ảnh lót nền thành công.")
except FileNotFoundError:
    print("Cảnh báo: Không tìm thấy ảnh ground_tile.png. Sẽ dùng nền màu xám kẻ ô.")

# --- BIẾN TOÀN CỤC ---
score = 0
game_state = "START_MENU" # CẬP NHẬT: Mới bật game sẽ ở màn hình chờ
TOTAL_ENEMIES = 50
enemies_spawned = 0
enemies_killed = 0

SPAWN_ENEMY_EVENT = pygame.USEREVENT + 1
pygame.time.set_timer(SPAWN_ENEMY_EVENT, 2000)

walls = [
    Wall(1000, 800, 400, 80), Wall(1180, 600, 80, 400), Wall(200, 200, 400, 80),
    Wall(200, 200, 80, 300), Wall(400, 500, 200, 80), Wall(1800, 200, 400, 80),
    Wall(2160, 200, 80, 300), Wall(1600, 400, 80, 200), Wall(200, 1200, 80, 400),
    Wall(200, 1600, 400, 80), Wall(600, 1300, 300, 80), Wall(2000, 1200, 80, 400),
    Wall(1800, 1600, 400, 80), Wall(1500, 1400, 80, 200), Wall(800, 300, 200, 80),
    Wall(1400, 600, 80, 200), Wall(800, 1100, 80, 200), Wall(1400, 1000, 300, 80),
]

# --- CẬP NHẬT: TRỒNG CỎ NGẪU NHIÊN 3 LOẠI ---
bush_images = ['bush1.png', 'bush2.png', 'bush3.png']

bushes = [
    Bush(400, 300, 256, 256, random.choice(bush_images)),
    Bush(1600, 800, 256, 256, random.choice(bush_images)),
    Bush(800, 1400, 256, 256, random.choice(bush_images)),
    Bush(1800, 400, 200, 200, random.choice(bush_images)),
    Bush(1000, 300, 200, 200, random.choice(bush_images))
]

player = Tank(1000, 1000)
player_bullets = []
enemy_bullets = []
enemies = []
items = []
explosions = []
tracks = []
# CẬP NHẬT: Hàm Reset Game chuyên nghiệp
def reset_game():
    global score, enemies_spawned, enemies_killed, player, player_bullets, enemy_bullets, enemies, items
    score = 0
    enemies_spawned = 0
    enemies_killed = 0
    player = Tank(1000, 1000)
    player_bullets.clear()
    enemy_bullets.clear()
    enemies.clear()
    items.clear()
    explosions.clear()
    tracks.clear()
running = True
while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

        # 1. XỬ LÝ SỰ KIỆN: MÀN HÌNH CHỜ (START MENU)
        if game_state == "START_MENU":
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_RETURN: # Nhấn ENTER để vào chơi
                    reset_game()
                    game_state = "PLAYING"
                elif event.key == pygame.K_q or event.key == pygame.K_ESCAPE:
                    running = False

        # 2. XỬ LÝ SỰ KIỆN: KHI ĐANG CHƠI (PLAYING)
        elif game_state == "PLAYING":
            if event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1:
                    new_bullet = player.shoot()
                    if new_bullet: player_bullets.append(new_bullet)
                elif event.button == 3:
                    h_bullet = player.shoot_homing()
                    if h_bullet: player_bullets.append(h_bullet)

            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_q:
                    spread_bullets = player.shoot_spread()
                    if spread_bullets: player_bullets.extend(spread_bullets)
                elif event.key == pygame.K_ESCAPE: # Nhấn ESC để Tạm dừng
                    game_state = "PAUSED"

            elif event.type == SPAWN_ENEMY_EVENT:
                if enemies_spawned < TOTAL_ENEMIES and len(enemies) < 8:
                    valid_position = False
                    while not valid_position:
                        random_x = random.randint(20, MAP_WIDTH - 20)
                        random_y = random.randint(20, MAP_HEIGHT - 20)
                        test_rect = pygame.Rect(random_x - 20, random_y - 20, 40, 40)
                        collision = False
                        for wall in walls:
                            if test_rect.colliderect(wall.rect):
                                collision = True
                                break
                        if not collision:
                            valid_position = True

                    enemy_types = [EnemyTank, EnemyTank, EnemyTank, SniperEnemy, KamikazeEnemy]
                    selected_enemy_class = random.choice(enemy_types)
                    enemies.append(selected_enemy_class(random_x, random_y))
                    enemies_spawned += 1

        # 3. XỬ LÝ SỰ KIỆN: KHI TẠM DỪNG (PAUSED)
        elif game_state == "PAUSED":
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE or event.key == pygame.K_c:
                    game_state = "PLAYING" # Trở lại chơi
                elif event.key == pygame.K_q:
                    game_state = "START_MENU" # Thoát ra Menu chính

        # 4. XỬ LÝ SỰ KIỆN: KHI GAME OVER HOẶC CHIẾN THẮNG
        elif game_state in ["GAME_OVER", "VICTORY"]:
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_q:
                    game_state = "START_MENU" # Đổi lại thành ra Menu chính thay vì thoát hẳn
                elif event.key == pygame.K_r:
                    reset_game()
                    game_state = "PLAYING"

    # ==========================================
    # LOGIC MÁY TÍNH (Chỉ cập nhật tọa độ khi đang PLAYING)
    # ==========================================
    if game_state == "PLAYING":
        keys = pygame.key.get_pressed()
        player.move(keys, walls, tracks)

        for track in tracks[:]:
            track.update()
            if track.is_finished:
                tracks.remove(track)

        current_time = pygame.time.get_ticks()

        player_rect = pygame.Rect(player.x - player.size//2, player.y - player.size//2, player.size, player.size)
        player.is_hidden = False
        for bush in bushes:
            # Thu nhỏ hitbox bụi cỏ lại thật sâu (trừ đi 140 hoặc 160 pixel tùy ảnh của bạn)
            shrunk_bush_rect = bush.rect.inflate(-120, -120) 
            
            # CẬP NHẬT: Bắt buộc TÂM xe tank (player.x, player.y) phải nằm trong hitbox này
            if shrunk_bush_rect.collidepoint(player.x, player.y):
                player.is_hidden = True
                break

        is_actually_hidden = player.is_hidden and (current_time > player.reveal_timer)

        for enemy in enemies[:]:
            enemy.is_hidden = False
            for bush in bushes:
                shrunk_bush_rect = bush.rect.inflate(-160, -160)
                
                # Kẻ địch cũng phải có tâm xe nằm trong bụi cỏ mới tàng hình
                if shrunk_bush_rect.collidepoint(enemy.x, enemy.y):
                    enemy.is_hidden = True
                    break

            enemy.move_towards_player(player.x, player.y, walls, is_actually_hidden, tracks)
            new_bullet = enemy.shoot(player.x, player.y, is_actually_hidden)
            if new_bullet:
                enemy_bullets.append(new_bullet)

            if isinstance(enemy, KamikazeEnemy):
                dist_to_player = math.hypot(player.x - enemy.x, player.y - enemy.y)
                if dist_to_player < (player.size // 2) + (enemy.size // 2):
                    if not player.is_invincible:
                        player.hp -= 30
                        if player.hp <= 0:
                            player.hp = 0
                            game_state = "GAME_OVER"

                    enemies.remove(enemy)
                    score += 10
                    enemies_killed += 1
                    if enemies_killed >= TOTAL_ENEMIES:
                        game_state = "VICTORY"

        for bullet in player_bullets[:]:
            if isinstance(bullet, HomingBullet):
                bullet.move_homing(enemies)
            else:
                bullet.move()

            hit_something = False
            for enemy in enemies[:]:
                distance = math.hypot(bullet.x - enemy.x, bullet.y - enemy.y)
                if distance < (enemy.size // 2) + bullet.radius:
                    enemy.hp -= 15
                    hit_something = True
                    if enemy.hp <= 0:
                        if explosion_frames: # Chỉ tạo nếu load ảnh thành công
                            from effects import Explosion # Import tại chỗ để tránh lỗi import vòng
                            explosions.append(Explosion(enemy.x, enemy.y, explosion_frames))
                        if random.random() < 0.3:
                            item_type = random.choice(["HP", "MP", "STAR"])
                            items.append(Item(enemy.x, enemy.y, item_type))
                        enemies.remove(enemy)
                        score += 10
                        enemies_killed += 1
                        if enemies_killed >= TOTAL_ENEMIES:
                            game_state = "VICTORY"
                    break

            if not hit_something:
                bullet_rect = pygame.Rect(bullet.x - bullet.radius, bullet.y - bullet.radius, bullet.radius * 2, bullet.radius * 2)
                for wall in walls:
                    if bullet_rect.colliderect(wall.rect):
                        hit_something = True
                        break

            if hit_something or (bullet.x < 0 or bullet.x > MAP_WIDTH or bullet.y < 0 or bullet.y > MAP_HEIGHT):
                player_bullets.remove(bullet)

        for item in items[:]:
            if current_time - item.spawn_time > item.lifespan:
                items.remove(item)
            else:
                item_rect = pygame.Rect(item.x - item.size//2, item.y - item.size//2, item.size, item.size)
                if player_rect.colliderect(item_rect):
                    if item.item_type == "HP":
                        player.hp = min(player.max_hp, player.hp + 50)
                    elif item.item_type == "MP":
                        player.mp = min(player.max_mp, player.mp + 50)
                    elif item.item_type == "STAR":
                        player.is_invincible = True
                        player.invincible_start_time = current_time
                    items.remove(item)

        # --- CẬP NHẬT LOGIC HIỆU ỨNG NỔ (EXPLOSIONS) ---
        for explosion in explosions[:]:
            explosion.update() # Cho nổ chạy theo thời gian
            if explosion.is_finished: # Nếu đã nổ xong 8 frame
                explosions.remove(explosion) # Xóa khỏi list để giải phóng memory

        for bullet in enemy_bullets[:]:
            bullet.move()
            hit_something = False

            distance = math.hypot(bullet.x - player.x, bullet.y - player.y)
            if distance < (player.size // 2) + bullet.radius:
                hit_something = True
                if not player.is_shielded and not player.is_invincible:
                    if isinstance(bullet, SniperBullet):
                        player.hp -= 20
                    else:
                        player.hp -= 10

                    if player.hp <= 0:
                        player.hp = 0
                        if explosion_frames:
                            from effects import Explosion
                            explosions.append(Explosion(player.x, player.y, explosion_frames))
                        game_state = "GAME_OVER"

            if not hit_something:
                bullet_rect = pygame.Rect(bullet.x - bullet.radius, bullet.y - bullet.radius, bullet.radius * 2, bullet.radius * 2)
                for wall in walls:
                    if bullet_rect.colliderect(wall.rect):
                        hit_something = True
                        break

            if hit_something or (bullet.x < 0 or bullet.x > MAP_WIDTH or bullet.y < 0 or bullet.y > MAP_HEIGHT):
                enemy_bullets.remove(bullet)

    # ==========================================
    # XUẤT HÌNH ẢNH (DRAWING)
    # ==========================================

    if game_state == "START_MENU":
        # Vẽ màn hình Menu chính
        screen.fill((30, 40, 50)) # Nền màu xanh đen mờ ảo
        title_text = title_font.render("BANG BANG 2D", True, YELLOW)
        title_rect = title_text.get_rect(center=(WIDTH // 2, HEIGHT // 3))
        screen.blit(title_text, title_rect)

        start_text = font.render("Nhấn [ENTER] để Bắt đầu", True, WHITE)
        start_rect = start_text.get_rect(center=(WIDTH // 2, HEIGHT // 2 + 50))
        screen.blit(start_text, start_rect)

        quit_text = small_font.render("Nhấn [ESC] hoặc [Q] để Thoát", True, GRAY)
        quit_rect = quit_text.get_rect(center=(WIDTH // 2, HEIGHT // 2 + 100))
        screen.blit(quit_text, quit_rect)

    else:
        # Nếu đang ở các trạng thái khác (PLAYING, PAUSED, GAME_OVER), vẽ thế giới game làm nền
        camera_x = player.x - WIDTH // 2
        camera_y = player.y - HEIGHT // 2
        camera_x = max(0, min(camera_x, MAP_WIDTH - WIDTH))
        camera_y = max(0, min(camera_y, MAP_HEIGHT - HEIGHT))

        # ==========================================
        # CẬP NHẬT MỚI: VẼ MẶT ĐẤT LÓT GẠCH
        # ==========================================
        if using_bg_sprite:
            # Tính toán vị trí bắt đầu lát gạch sao cho nó trượt theo camera
            start_x = - (camera_x % bg_tile_w)
            start_y = - (camera_y % bg_tile_h)
            
            # Lát gạch cho toàn bộ màn hình hiển thị
            for x in range(int(start_x), WIDTH, bg_tile_w):
                for y in range(int(start_y), HEIGHT, bg_tile_h):
                    screen.blit(ground_tile, (x, y))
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
        for track in tracks: 
            track.draw(screen, camera_x, camera_y)
        for wall in walls: wall.draw(screen, camera_x, camera_y)
        for bush in bushes: bush.draw(screen, camera_x, camera_y)
        for item in items: item.draw(screen, camera_x, camera_y)
        for enemy in enemies: enemy.draw(screen, player.x, player.y, camera_x, camera_y)
            
        if player.hp > 0: player.draw(screen, camera_x, camera_y)
        
        for bullet in player_bullets: bullet.draw(screen, camera_x, camera_y)
        for bullet in enemy_bullets: bullet.draw(screen, camera_x, camera_y)
        for explosion in explosions:
            explosion.draw(screen, camera_x, camera_y)

        # Vẽ điểm và số địch (chỉ hiện khi PLAYING hoặc PAUSED)
        if game_state in ["PLAYING", "PAUSED"]:
            score_text = font.render(f"Điểm: {score}", True, BLACK)
            screen.blit(score_text, (10, 10))
            enemies_left = TOTAL_ENEMIES - enemies_killed
            enemy_text = font.render(f"Địch còn: {enemies_left}", True, RED)
            screen.blit(enemy_text, (WIDTH - 200, 10))

        # Vẽ thanh kỹ năng (chỉ hiện khi đang sống)
        if game_state in ["PLAYING", "PAUSED"] and player.hp > 0:
            current_time = pygame.time.get_ticks()
            skills_ui = [
                {"name": "LƯỚT", "key": "SPACE", "last_time": player.last_dash_time, "cooldown": player.dash_cooldown, "color": YELLOW},
                {"name": "KHIÊN", "key": "E", "last_time": player.last_shield_time, "cooldown": player.shield_cooldown, "color": (255, 255, 255)},
                {"name": "CHÙM", "key": "Q", "last_time": player.last_spread_time, "cooldown": player.spread_cooldown, "color": (255, 165, 0)},
                {"name": "ĐUỔI", "key": "CH.PHẢI", "last_time": player.last_homing_time, "cooldown": player.homing_cooldown, "color": (255, 0, 255)}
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

                key_text = tiny_font.render(skill["key"], True, (200, 200, 200))
                screen.blit(key_text, (box_x + 5, start_y + 5))
                name_text = tiny_font.render(skill["name"], True, skill["color"])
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
                    cd_text = font.render(seconds_left, True, RED)
                    cd_rect = cd_text.get_rect(center=box_rect.center)
                    screen.blit(cd_text, cd_rect)

        # ==========================================
        # VẼ LỚP PHỦ MENU CHỒNG LÊN TRÊN CÙNG
        # ==========================================
        if game_state == "PAUSED":
            overlay = pygame.Surface((WIDTH, HEIGHT))
            overlay.set_alpha(150)
            overlay.fill(BLACK)
            screen.blit(overlay, (0, 0))

            pause_text = large_font.render("TẠM DỪNG", True, WHITE)
            pause_rect = pause_text.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 50))
            screen.blit(pause_text, pause_rect)

            instruction_text = small_font.render("Nhấn [ESC] để Tiếp tục  |  Nhấn [Q] về Menu", True, (255, 255, 255))
            instruction_rect = instruction_text.get_rect(center=(WIDTH // 2, HEIGHT // 2 + 50))
            screen.blit(instruction_text, instruction_rect)

        elif game_state in ["GAME_OVER", "VICTORY"]:
            overlay = pygame.Surface((WIDTH, HEIGHT))
            overlay.set_alpha(150)
            overlay.fill(BLACK)
            screen.blit(overlay, (0, 0))

            if game_state == "GAME_OVER":
                main_text = large_font.render("GAME OVER", True, RED)
            else:
                main_text = large_font.render("CHIẾN THẮNG!", True, YELLOW)

            main_rect = main_text.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 50))
            screen.blit(main_text, main_rect)

            instruction_text = small_font.render("Nhấn [R] để Chơi lại  |  Nhấn [Q] về Menu", True, (255, 255, 255))
            instruction_rect = instruction_text.get_rect(center=(WIDTH // 2, HEIGHT // 2 + 50))
            screen.blit(instruction_text, instruction_rect)

    pygame.display.flip()
    clock.tick(FPS)

pygame.quit()
sys.exit()