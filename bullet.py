import pygame
import math
from settings import *

class Bullet:
    def __init__(self, x, y, angle_rad):
        self.x = x
        self.y = y
        self.speed = 10 
        self.radius = 5 
        
        self.dx = math.cos(angle_rad) * self.speed
        self.dy = math.sin(angle_rad) * self.speed

    def move(self):
        self.x += self.dx
        self.y += self.dy

    def draw(self, surface, offset_x, offset_y):
        draw_x = int(self.x - offset_x)
        draw_y = int(self.y - offset_y)
        pygame.draw.circle(surface, YELLOW, (draw_x, draw_y), self.radius)

class HomingBullet(Bullet):
    def __init__(self, x, y, angle_rad):
        super().__init__(x, y, angle_rad)
        self.speed = 7           
        self.turn_speed = 0.08   
        self.radius = 6          

    def move_homing(self, enemies):
        target = None
        min_dist = float('inf')
        current_time = pygame.time.get_ticks()
        
        for enemy in enemies:
            is_enemy_hidden = enemy.is_hidden and (current_time > enemy.reveal_timer)
            if is_enemy_hidden:
                continue 
                
            dist = math.hypot(enemy.x - self.x, enemy.y - self.y)
            if dist < min_dist:
                min_dist = dist
                target = enemy
                
        if target and min_dist < 400:
            target_angle = math.atan2(target.y - self.y, target.x - self.x)
            current_angle = math.atan2(self.dy, self.dx)
            
            diff = (target_angle - current_angle + math.pi) % (2 * math.pi) - math.pi
            
            if diff > self.turn_speed:
                current_angle += self.turn_speed
            elif diff < -self.turn_speed:
                current_angle -= self.turn_speed
            else:
                current_angle = target_angle 
                
            self.dx = math.cos(current_angle) * self.speed
            self.dy = math.sin(current_angle) * self.speed
            
        self.x += self.dx
        self.y += self.dy

    def draw(self, surface, offset_x, offset_y):
        draw_x = int(self.x - offset_x)
        draw_y = int(self.y - offset_y)
        pygame.draw.circle(surface, (255, 0, 255), (draw_x, draw_y), self.radius)

# --- TÍNH NĂNG MỚI: ĐẠN BẮN TỈA BAY NHANH ---
class SniperBullet(Bullet):
    def __init__(self, x, y, angle_rad):
        super().__init__(x, y, angle_rad)
        self.speed = 18  # Bay cực nhanh
        self.radius = 4  # Đạn nhỏ gọn

    def draw(self, surface, offset_x, offset_y):
        draw_x = int(self.x - offset_x)
        draw_y = int(self.y - offset_y)
        # Đạn bắn tỉa có màu Xanh lơ (Cyan)
        pygame.draw.circle(surface, (0, 255, 255), (draw_x, draw_y), self.radius)