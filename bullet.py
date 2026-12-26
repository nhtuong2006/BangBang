import pygame
import math
from settings import *
from game_clock import game_clock
from assets import load_bullet_sprite

def hits_wall(x, y, radius, walls):
    rect = pygame.Rect(x - radius, y - radius, radius * 2, radius * 2)
    return any(rect.colliderect(wall.rect) for wall in walls)

def muzzle_position(x, y, angle_rad, length, walls):
    """Vị trí đầu nòng, tính từ trục tháp pháo (x, y).

    Dò dần từ trục ra và dừng trước bức tường đầu tiên, để đạn không xuất hiện
    bên trong hoặc phía sau tường khi xe đứng sát tường.
    """
    steps = max(1, math.ceil(length / 5))
    muzzle = (x, y)
    for i in range(1, steps + 1):
        distance = length * i / steps
        point = (x + math.cos(angle_rad) * distance, y + math.sin(angle_rad) * distance)
        if hits_wall(*point, BULLET_RADIUS, walls):
            break
        muzzle = point
    return muzzle

class Bullet:
    SPEED = BULLET_SPEED
    IMAGE = 'bullet.png'
    IMAGE_LENGTH = BULLET_LENGTH
    FALLBACK_COLOR = YELLOW # Màu hình tròn dự phòng khi thiếu ảnh
    GLOW = (30, (200, 105, 35)) # Quầng sáng: (bán kính, màu)

    def __init__(self, x, y, angle_rad):
        self.x = x
        self.y = y
        self.speed = self.SPEED
        self.radius = BULLET_RADIUS

        self.dx = math.cos(angle_rad) * self.speed
        self.dy = math.sin(angle_rad) * self.speed

        self.sprite = load_bullet_sprite(self.IMAGE, self.IMAGE_LENGTH)

    def is_blocked(self, walls):
        """Đạn chạm tường hoặc bay ra ngoài map."""
        return (hits_wall(self.x, self.y, self.radius, walls)
                or not (0 <= self.x <= MAP_WIDTH and 0 <= self.y <= MAP_HEIGHT))

    def move(self):
        self.x += self.dx
        self.y += self.dy

    def draw(self, surface, offset_x, offset_y):
        draw_x = self.x - offset_x
        draw_y = self.y - offset_y
        if self.sprite:
            self.sprite.draw(surface, draw_x, draw_y, math.degrees(math.atan2(self.dy, self.dx)))
        else:
            pygame.draw.circle(surface, self.FALLBACK_COLOR, (int(draw_x), int(draw_y)), self.radius)

class HomingBullet(Bullet):
    IMAGE = 'follow.png'
    IMAGE_LENGTH = HOMING_BULLET_LENGTH
    FALLBACK_COLOR = (255, 0, 255)
    GLOW = (32, (210, 70, 90))

    def __init__(self, x, y, angle_rad):
        super().__init__(x, y, angle_rad)
        self.speed = HOMING_BULLET_SPEED # Chỉ áp dụng khi đã khóa mục tiêu
        self.turn_speed = HOMING_TURN_SPEED

    def move_homing(self, enemies):
        target = None
        min_dist = float('inf')
        current_time = game_clock.get_ticks()
        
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

class SniperBullet(Bullet):
    SPEED = SNIPER_BULLET_SPEED
    IMAGE = 'bullet_sniper.png'
    IMAGE_LENGTH = SNIPER_BULLET_LENGTH
    FALLBACK_COLOR = (0, 255, 255)
    GLOW = (40, (40, 150, 200))
