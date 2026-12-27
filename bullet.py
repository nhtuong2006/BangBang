import pygame
import math
from settings import *
from game_clock import game_clock
from assets import load_bullet_sprite, load_dart_sprite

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

# Đạn người chơi: thuôn tròn, vàng hoặc xanh. Đạn địch: góc cạnh, viền tối, đỏ hoặc hồng.
class Bullet:
    DAMAGE = PLAYER_BULLET_DAMAGE
    SPEED = BULLET_SPEED
    IMAGE = 'bullet.png'
    IMAGE_LENGTH = BULLET_LENGTH
    FALLBACK_COLOR = YELLOW # Màu hình tròn dự phòng khi thiếu ảnh
    RAMP = ((255, 120, 0), (255, 176, 20), (255, 222, 70), (255, 255, 225)) # Màu từ chỗ tối tới chỗ sáng của ảnh
    GLOW = (30, (190, 140, 30)) # Quầng sáng: (bán kính, màu)

    def __init__(self, x, y, angle_rad, damage=None, speed=None):
        self.x = x
        self.y = y
        self.damage = self.DAMAGE if damage is None else damage
        self.speed = self.SPEED if speed is None else speed
        self.radius = BULLET_RADIUS
        self.is_extra = False # Viên phụ từ nâng cấp "Thêm đạn"
        self.shooter = None # Loại địch đã bắn (EnemyTank.KIND), để thống kê sát thương

        self.dx = math.cos(angle_rad) * self.speed
        self.dy = math.sin(angle_rad) * self.speed

        self.sprite = self.load_sprite()

    def load_sprite(self):
        return load_bullet_sprite(self.IMAGE, self.IMAGE_LENGTH, self.RAMP)

    def speed_up(self, factor):
        self.speed *= factor
        self.dx *= factor
        self.dy *= factor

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
    FALLBACK_COLOR = (0, 200, 255)
    RAMP = ((0, 120, 220), (40, 190, 255), (170, 245, 255), (255, 255, 255))
    GLOW = (34, (25, 130, 210))

    def __init__(self, x, y, angle_rad):
        super().__init__(x, y, angle_rad)
        self.speed = HOMING_BULLET_SPEED # Chỉ áp dụng khi đã khóa mục tiêu
        self.turn_speed = HOMING_TURN_SPEED

    def speed_up(self, factor):
        super().speed_up(factor)
        self.turn_speed *= factor # Bay nhanh hơn mà vẫn ôm cua gọn như cũ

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

class BlastBullet(Bullet):
    """Đạn nổ: chạm địch hoặc tường thì Game cho nổ lan."""
    DAMAGE = BLAST_DAMAGE
    IMAGE_LENGTH = 50
    RAMP = ((214, 52, 0), (255, 122, 20), (255, 190, 60), (255, 250, 205))
    GLOW = (44, (220, 110, 25))

class PierceBullet(Bullet):
    """Đạn xuyên: trúng địch thì bay tiếp, mỗi địch chỉ dính một lần."""
    DAMAGE = PIERCE_DAMAGE
    SPEED = PIERCE_BULLET_SPEED
    IMAGE_LENGTH = 62
    RAMP = ((70, 90, 240), (120, 170, 255), (190, 225, 255), (255, 255, 255))
    GLOW = (44, (70, 110, 230))

    def __init__(self, x, y, angle_rad):
        super().__init__(x, y, angle_rad)
        self.already_hit = set()

class ChargeBullet(Bullet):
    """Phát tích lực, power từ 0 tới 1: càng đầy càng to và đau."""
    SPEED = CHARGE_BULLET_SPEED
    RAMP = ((40, 170, 220), (120, 230, 250), (220, 255, 250), (255, 255, 255))

    def __init__(self, x, y, angle_rad, power):
        low, high = CHARGE_DAMAGE
        self.IMAGE_LENGTH = 38 + 4 * round(8 * power) # Vài cỡ thôi để dùng lại ảnh
        self.GLOW = (30 + 4 * round(7 * power), (60, 190, 215))
        super().__init__(x, y, angle_rad, damage=round(low + (high - low) * power))
        self.power = power

class EnemyBullet(Bullet):
    """Đạn thường của địch: bay và va chạm y như Bullet, chỉ khác hình: mũi tên có ngạnh."""
    DAMAGE = ENEMY_BULLET_DAMAGE
    SIZE = ENEMY_BULLET_SIZE
    OUTLINE = ((1, 0.5), (0.5, 0), (0.56, 0.3), (0, 0.12), (0.2, 0.5), (0, 0.88), (0.56, 0.7), (0.5, 1))
    RAMP = ((190, 0, 40), (255, 30, 60), (255, 70, 90), (255, 225, 225))
    EDGE_COLOR = (54, 0, 14)
    GLOW = (34, (215, 25, 45))

    def load_sprite(self):
        return load_dart_sprite(self.IMAGE, self.SIZE, self.OUTLINE, self.RAMP, self.EDGE_COLOR)

class SniperBullet(EnemyBullet):
    """Hình kim dài có ngạnh ở đuôi."""
    DAMAGE = SNIPER_BULLET_DAMAGE
    SPEED = SNIPER_BULLET_SPEED
    IMAGE = 'bullet_sniper.png'
    SIZE = (SNIPER_BULLET_LENGTH, 15)
    OUTLINE = ((1, 0.5), (0.62, 0.12), (0.2, 0.26), (0, 0), (0.1, 0.5), (0, 1), (0.2, 0.74), (0.62, 0.88))
    RAMP = ((200, 0, 90), (255, 30, 120), (255, 90, 160), (255, 235, 245))
    GLOW = (42, (220, 20, 85))

class BossBullet(EnemyBullet):
    DAMAGE = BOSS_BULLET_DAMAGE
