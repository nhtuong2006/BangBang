import pygame
import math
from settings import *

class Bullet:
    def __init__(self, x, y, angle_rad):
        self.x = x
        self.y = y
        self.speed = BULLET_SPEED
        self.radius = BULLET_RADIUS
        
        self.dx = math.cos(angle_rad) * self.speed
        self.dy = math.sin(angle_rad) * self.speed

        # ==========================================
        # TẢI ĐỒ HỌA CHO ĐẠN THƯỜNG
        # ==========================================
        self.using_sprites = False
        try:
            raw_image = pygame.image.load('bullet.png').convert_alpha()
            # Ép kích thước ảnh đạn (ví dụ: Dài gấp 3 lần bán kính, rộng gấp 2)
            self.original_image = pygame.transform.scale(raw_image, (self.radius * 3, self.radius * 2))
            self.using_sprites = True
        except FileNotFoundError:
            pass

    def move(self):
        self.x += self.dx
        self.y += self.dy

    def draw(self, surface, offset_x, offset_y):
        draw_x = int(self.x - offset_x)
        draw_y = int(self.y - offset_y)
        
        if self.using_sprites:
            # Tính toán góc bay hiện tại để xoay ảnh đạn
            angle_deg = math.degrees(math.atan2(self.dy, self.dx))
            rotated_image = pygame.transform.rotate(self.original_image, -angle_deg)
            img_rect = rotated_image.get_rect(center=(draw_x, draw_y))
            surface.blit(rotated_image, img_rect)
        else:
            # Nếu không có ảnh thì vẽ hình tròn Vàng như cũ
            pygame.draw.circle(surface, YELLOW, (draw_x, draw_y), self.radius)

class HomingBullet(Bullet):
    def __init__(self, x, y, angle_rad):
        super().__init__(x, y, angle_rad)
        self.speed = HOMING_BULLET_SPEED
        self.turn_speed = HOMING_TURN_SPEED
        self.radius = BULLET_RADIUS

        # ==========================================
        # TẢI ĐỒ HỌA CHO ĐẠN ĐUỔI
        # ==========================================
        self.using_sprites = False
        try:
            raw_image = pygame.image.load('follow.png').convert_alpha()
            self.original_image = pygame.transform.scale(raw_image, (self.radius * 3, self.radius * 2))
            self.using_sprites = True
        except FileNotFoundError:
            pass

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
                
        if target and min_dist < HOMING_RANGE:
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
        
        if self.using_sprites:
            angle_deg = math.degrees(math.atan2(self.dy, self.dx))
            rotated_image = pygame.transform.rotate(self.original_image, -angle_deg)
            img_rect = rotated_image.get_rect(center=(draw_x, draw_y))
            surface.blit(rotated_image, img_rect)
        else:
            pygame.draw.circle(surface, (255, 0, 255), (draw_x, draw_y), self.radius)

class SniperBullet(Bullet):
    def __init__(self, x, y, angle_rad):
        super().__init__(x, y, angle_rad)
        self.radius = BULLET_RADIUS

        # ==========================================
        # TẢI ĐỒ HỌA CHO ĐẠN BẮN TỈA
        # ==========================================
        self.using_sprites = False
        try:
            raw_image = pygame.image.load('bullet_sniper.png').convert_alpha()
            # Đạn bắn tỉa thường thon và dài hơn
            self.original_image = pygame.transform.scale(raw_image, (self.radius * 6, self.radius * 2))
            self.using_sprites = True
        except FileNotFoundError:
            pass

    def draw(self, surface, offset_x, offset_y):
        draw_x = int(self.x - offset_x)
        draw_y = int(self.y - offset_y)
        
        if self.using_sprites:
            angle_deg = math.degrees(math.atan2(self.dy, self.dx))
            rotated_image = pygame.transform.rotate(self.original_image, -angle_deg)
            img_rect = rotated_image.get_rect(center=(draw_x, draw_y))
            surface.blit(rotated_image, img_rect)
        else:
            pygame.draw.circle(surface, (0, 255, 255), (draw_x, draw_y), self.radius)
