import pygame
import sys
import random
import math
from settings import *
from tank import Tank
from enemy import EnemyTank, SniperEnemy, KamikazeEnemy # CẬP NHẬT IMPORT
from wall import Wall
from bullet import Bullet, HomingBullet, SniperBullet   # CẬP NHẬT IMPORT
from item import Item
from bush import Bush 

pygame.init()
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Game Bắn Tank 2D - Đa dạng Kẻ Địch")
clock = pygame.time.Clock()

font = pygame.font.SysFont('tahoma', 36)
large_font = pygame.font.SysFont('tahoma', 80, bold=True)
small_font = pygame.font.SysFont('tahoma', 24) 
tiny_font = pygame.font.SysFont('tahoma', 14, bold=True)

score = 0
game_state = "PLAYING"
TOTAL_ENEMIES = 50
enemies_spawned = 0
enemies_killed = 0

SPAWN_ENEMY_EVENT = pygame.USEREVENT + 1
pygame.time.set_timer(SPAWN_ENEMY_EVENT, 2000)

walls = [
    Wall(1000, 800, 400, 40), Wall(1180, 600, 40, 400), Wall(200, 200, 400, 40),
    Wall(200, 200, 40, 300), Wall(400, 500, 200, 40), Wall(1800, 200, 400, 40),
    Wall(2160, 200, 40, 300), Wall(1600, 400, 40, 200), Wall(200, 1200, 40, 400),
    Wall(200, 1600, 400, 40), Wall(600, 1300, 300, 40), Wall(2000, 1200, 40, 400),
    Wall(1800, 1600, 400, 40), Wall(1500, 1400, 40, 200), Wall(800, 300, 200, 40),
    Wall(1400, 600, 40, 200), Wall(800, 1100, 40, 200), Wall(1400, 1000, 300, 40),
]

bushes = [
    Bush(400, 300, 300, 200), Bush(1600, 800, 250, 250), Bush(800, 1400, 400, 200),
    Bush(1800, 400, 200, 300), Bush(1000, 300, 250, 150)
]

player = Tank(1000, 1000)
player_bullets = []
enemy_bullets = []
enemies = []
items = []

running = True
while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        
        if game_state == "PLAYING":
            if event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1: 
                    player_bullets.append(player.shoot())
                elif event.button == 3: 
                    h_bullet = player.shoot_homing()
                    if h_bullet:
                        player_bullets.append(h_bullet)
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_q:
                    spread_bullets = player.shoot_spread()
                    if spread_bullets:
                        player_bullets.extend(spread_bullets)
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
                    
                    # --- CHỌN NGẪU NHIÊN LOẠI KẺ ĐỊCH ---
                    # Tỷ lệ: 60% Tank Thường, 20% Bắn tỉa, 20% Cảm tử
                    enemy_types = [EnemyTank, EnemyTank, EnemyTank, SniperEnemy, KamikazeEnemy]
                    selected_enemy_class = random.choice(enemy_types)
                    enemies.append(selected_enemy_class(random_x, random_y))
                    
                    enemies_spawned += 1

        elif game_state in ["GAME_OVER", "VICTORY"]:
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_q:
                    running = False 
                elif event.key == pygame.K_r:
                    game_state = "PLAYING"
                    score = 0
                    enemies_spawned = 0
                    enemies_killed = 0
                    player = Tank(1000, 1000) 
                    player_bullets.clear()    
                    enemy_bullets.clear()     
                    enemies.clear()
                    items.clear()           

    if game_state == "PLAYING":
        keys = pygame.key.get_pressed()
        player.move(keys, walls)
        
        current_time = pygame.time.get_ticks()
        
        player_rect = pygame.Rect(player.x - player.size//2, player.y - player.size//2, player.size, player.size)
        player.is_hidden = False
        for bush in bushes:
            if player_rect.colliderect(bush.rect):
                player.is_hidden = True
                break
                
        is_actually_hidden = player.is_hidden and (current_time > player.reveal_timer)
        
        for enemy in enemies[:]:
            enemy_rect = pygame.Rect(enemy.x - enemy.size//2, enemy.y - enemy.size//2, enemy.size, enemy.size)
            enemy.is_hidden = False
            for bush in bushes:
                if enemy_rect.colliderect(bush.rect):
                    enemy.is_hidden = True
                    break
            
            enemy.move_towards_player(player.x, player.y, walls, is_actually_hidden)
            new_bullet = enemy.shoot(player.x, player.y, is_actually_hidden)
            if new_bullet:
                enemy_bullets.append(new_bullet)

            # --- TÍNH NĂNG MỚI: XỬ LÝ KAMIKAZE PHÁT NỔ KHI CHẠM ---
            if isinstance(enemy, KamikazeEnemy):
                dist_to_player = math.hypot(player.x - enemy.x, player.y - enemy.y)
                if dist_to_player < (player.size // 2) + (enemy.size // 2):
                    # Nếu xe bạn không có vòng sáng bất tử thì sẽ ăn 30 sát thương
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

        for bullet in enemy_bullets[:]:
            bullet.move()
            hit_something = False 
            
            distance = math.hypot(bullet.x - player.x, bullet.y - player.y)
            if distance < (player.size // 2) + bullet.radius:
                hit_something = True
                if not player.is_shielded and not player.is_invincible: 
                    # --- TÍNH NĂNG MỚI: TÍNH SÁT THƯƠNG THEO LOẠI ĐẠN ---
                    if isinstance(bullet, SniperBullet):
                        player.hp -= 20 # Bắn tỉa cực rát
                    else:
                        player.hp -= 10 # Đạn thường
                        
                    if player.hp <= 0:
                        player.hp = 0
                        game_state = "GAME_OVER" 
                    
            if not hit_something: 
                bullet_rect = pygame.Rect(bullet.x - bullet.radius, bullet.y - bullet.radius, bullet.radius * 2, bullet.radius * 2)
                for wall in walls:
                    if bullet_rect.colliderect(wall.rect):
                        hit_something = True
                        break

            if hit_something or (bullet.x < 0 or bullet.x > MAP_WIDTH or bullet.y < 0 or bullet.y > MAP_HEIGHT):
                enemy_bullets.remove(bullet)

    camera_x = player.x - WIDTH // 2
    camera_y = player.y - HEIGHT // 2
    camera_x = max(0, min(camera_x, MAP_WIDTH - WIDTH))
    camera_y = max(0, min(camera_y, MAP_HEIGHT - HEIGHT))

    screen.fill(BG_COLOR)
    
    for wall in walls:
        wall.draw(screen, camera_x, camera_y)
        
    for bush in bushes: 
        bush.draw(screen, camera_x, camera_y)

    for item in items:
        item.draw(screen, camera_x, camera_y)

    for enemy in enemies:
        enemy.draw(screen, player.x, player.y, camera_x, camera_y)
        
    if player.hp > 0:
        player.draw(screen, camera_x, camera_y) 
    
    for bullet in player_bullets:
        bullet.draw(screen, camera_x, camera_y)
    for bullet in enemy_bullets:
        bullet.draw(screen, camera_x, camera_y)

    score_text = font.render(f"Điểm: {score}", True, BLACK)
    screen.blit(score_text, (10, 10))
    enemies_left = TOTAL_ENEMIES - enemies_killed
    enemy_text = font.render(f"Địch còn: {enemies_left}", True, RED)
    screen.blit(enemy_text, (WIDTH - 200, 10)) 

    if game_state == "PLAYING" and player.hp > 0:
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

    if game_state in ["GAME_OVER", "VICTORY"]:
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
        
        instruction_text = small_font.render("Nhấn [R] để Chơi lại  |  Nhấn [Q] để Thoát", True, (255, 255, 255))
        instruction_rect = instruction_text.get_rect(center=(WIDTH // 2, HEIGHT // 2 + 50))
        screen.blit(instruction_text, instruction_rect)

    pygame.display.flip()
    clock.tick(FPS)

pygame.quit()
sys.exit()