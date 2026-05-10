import pygame
import math
import random
from settings import *
from bullet import Bullet, SniperBullet # CẬP NHẬT IMPORT

# --- KẺ ĐỊCH THƯỜNG ---
class EnemyTank:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.speed = 1.5 
        self.size = 40
        self.max_hp = 30 
        self.hp = 30
        
        self.last_shot_time = pygame.time.get_ticks()
        self.shoot_delay = 1500 
        
        self.is_avoiding = False
        self.avoid_timer = 0
        self.avoid_angle = 0
        self.is_hidden = False
        self.reveal_timer = 0
        
        self.base_image = pygame.Surface((self.size, self.size), pygame.SRCALPHA)
        pygame.draw.rect(self.base_image, BLUE, (0, 0, self.size, self.size))

        self.turret_image = pygame.Surface((50, 10), pygame.SRCALPHA)
        pygame.draw.rect(self.turret_image, RED, (0, 0, 50, 10))
        self.original_turret = self.turret_image

    def move_towards_player(self, player_x, player_y, walls, player_is_hidden):
        current_time = pygame.time.get_ticks()
        if self.is_avoiding and current_time > self.avoid_timer:
            self.is_avoiding = False 

        if player_is_hidden and not self.is_avoiding:
            self.is_avoiding = True
            self.avoid_timer = current_time + 2000 
            self.avoid_angle = random.uniform(0, 2 * math.pi)

        if self.is_avoiding:
            dx = math.cos(self.avoid_angle) * self.speed
            dy = math.sin(self.avoid_angle) * self.speed
        else:
            angle_rad = math.atan2(player_y - self.y, player_x - self.x)
            dx = math.cos(angle_rad) * self.speed
            dy = math.sin(angle_rad) * self.speed

        half_size = self.size // 2
        hit_wall = False 

        self.x += dx
        rect_x = pygame.Rect(self.x - half_size, self.y - half_size, self.size, self.size)
        for wall in walls:
            if rect_x.colliderect(wall.rect):
                self.x -= dx
                hit_wall = True
                break

        self.y += dy
        rect_y = pygame.Rect(self.x - half_size, self.y - half_size, self.size, self.size)
        for wall in walls:
            if rect_y.colliderect(wall.rect):
                self.y -= dy
                hit_wall = True
                break

        if hit_wall and not self.is_avoiding:
            self.is_avoiding = True
            self.avoid_timer = current_time + 1000 
            self.avoid_angle = random.uniform(0, 2 * math.pi) 

    def shoot(self, player_x, player_y, player_is_hidden):
        if player_is_hidden:
            return None 
            
        current_time = pygame.time.get_ticks()
        if current_time - self.last_shot_time > self.shoot_delay:
            self.last_shot_time = current_time
            self.reveal_timer = current_time + 1000 
            angle_rad = math.atan2(player_y - self.y, player_x - self.x)
            return Bullet(self.x, self.y, angle_rad)
        return None

    def draw_health_bar(self, surface, offset_x, offset_y):
        bar_width = self.size
        bar_height = 5
        fill = (self.hp / self.max_hp) * bar_width
        draw_x = self.x - offset_x
        draw_y = self.y - offset_y
        
        outline_rect = pygame.Rect(draw_x - self.size//2, draw_y - self.size//2 - 15, bar_width, bar_height)
        fill_rect = pygame.Rect(draw_x - self.size//2, draw_y - self.size//2 - 15, fill, bar_height)
        pygame.draw.rect(surface, RED, outline_rect)
        pygame.draw.rect(surface, YELLOW, fill_rect) 
        pygame.draw.rect(surface, BLACK, outline_rect, 1)

    def draw(self, surface, player_x, player_y, offset_x, offset_y):
        current_time = pygame.time.get_ticks()
        is_actually_hidden = self.is_hidden and (current_time > self.reveal_timer)
        if is_actually_hidden: return 
            
        draw_x = self.x - offset_x
        draw_y = self.y - offset_y
        base_rect = self.base_image.get_rect(center=(draw_x, draw_y))
        surface.blit(self.base_image, base_rect)

        angle_rad = math.atan2(player_y - self.y, player_x - self.x)
        angle_deg = math.degrees(angle_rad)
        rotated_turret = pygame.transform.rotate(self.original_turret, -angle_deg)
        turret_rect = rotated_turret.get_rect(center=(draw_x, draw_y))
        surface.blit(rotated_turret, turret_rect)
        self.draw_health_bar(surface, offset_x, offset_y)

# --- KẺ ĐỊCH BẮN TỈA ---
class SniperEnemy(EnemyTank):
    def __init__(self, x, y):
        super().__init__(x, y)
        self.speed = 1.0     # Đi chậm hơn
        self.hp = 20         # Máu ít hơn
        self.max_hp = 20
        self.shoot_delay = 2500 # Bắn chậm nhưng đau
        
        # Đổi màu thân thành màu TÍM
        self.base_image.fill((0, 0, 0, 0))
        pygame.draw.rect(self.base_image, (128, 0, 128), (0, 0, self.size, self.size))

    def move_towards_player(self, player_x, player_y, walls, player_is_hidden):
        current_time = pygame.time.get_ticks()
        if self.is_avoiding and current_time > self.avoid_timer:
            self.is_avoiding = False 

        if player_is_hidden and not self.is_avoiding:
            self.is_avoiding = True
            self.avoid_timer = current_time + 2000 
            self.avoid_angle = random.uniform(0, 2 * math.pi)

        dist = math.hypot(player_x - self.x, player_y - self.y)
        
        if self.is_avoiding:
            dx = math.cos(self.avoid_angle) * self.speed
            dy = math.sin(self.avoid_angle) * self.speed
        else:
            angle_rad = math.atan2(player_y - self.y, player_x - self.x)
            # TÍNH NĂNG BẮN TỈA: Nếu cách người chơi < 500 thì đứng im ngắm bắn
            if dist < 500 and not player_is_hidden:
                dx = 0
                dy = 0
            else:
                dx = math.cos(angle_rad) * self.speed
                dy = math.sin(angle_rad) * self.speed

        half_size = self.size // 2
        hit_wall = False 

        self.x += dx
        rect_x = pygame.Rect(self.x - half_size, self.y - half_size, self.size, self.size)
        for wall in walls:
            if rect_x.colliderect(wall.rect):
                self.x -= dx
                hit_wall = True
                break

        self.y += dy
        rect_y = pygame.Rect(self.x - half_size, self.y - half_size, self.size, self.size)
        for wall in walls:
            if rect_y.colliderect(wall.rect):
                self.y -= dy
                hit_wall = True
                break

        if hit_wall and not self.is_avoiding:
            self.is_avoiding = True
            self.avoid_timer = current_time + 1000 
            self.avoid_angle = random.uniform(0, 2 * math.pi) 

    def shoot(self, player_x, player_y, player_is_hidden):
        if player_is_hidden: return None 
        current_time = pygame.time.get_ticks()
        if current_time - self.last_shot_time > self.shoot_delay:
            self.last_shot_time = current_time
            self.reveal_timer = current_time + 1000 
            angle_rad = math.atan2(player_y - self.y, player_x - self.x)
            # TRẢ VỀ ĐẠN BẮN TỈA
            return SniperBullet(self.x, self.y, angle_rad)
        return None

# --- KẺ ĐỊCH CẢM TỬ ---
class KamikazeEnemy(EnemyTank):
    def __init__(self, x, y):
        super().__init__(x, y)
        self.speed = 3.5  # Di chuyển cực kì nhanh
        self.hp = 40      # Trâu hơn một chút
        self.max_hp = 40
        
        # Đổi màu thân thành màu CAM
        self.base_image.fill((0, 0, 0, 0))
        pygame.draw.rect(self.base_image, (255, 140, 0), (0, 0, self.size, self.size))
        
        # Xóa nòng súng vì không biết bắn
        self.original_turret = pygame.Surface((0, 0), pygame.SRCALPHA)

    def shoot(self, player_x, player_y, player_is_hidden):
        return None # Không bao giờ bắn đạn