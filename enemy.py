import pygame
import math
import random
from settings import *
from game_clock import game_clock
from bullet import Bullet, SniperBullet
from assets import load_image
from effects import TrackMark

class EnemyTank:
    # Lớp con chỉ cần đổi các giá trị này
    SIZE = ENEMY_SIZE
    BODY_IMAGE = 'enemy_body.png'
    TURRET_SCALE = (ENEMY_TURRET_LENGTH, 0.3) # (dài, rộng) theo SIZE

    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.speed = ENEMY_SPEED
        self.size = self.SIZE
        self.max_hp = ENEMY_MAX_HP
        self.hp = self.max_hp
        
        self.last_shot_time = game_clock.get_ticks()
        self.shoot_delay = ENEMY_SHOOT_COOLDOWN
        
        self.is_avoiding = False
        self.avoid_timer = 0
        self.avoid_angle = 0
        self.is_hidden = False
        self.reveal_timer = 0
        
        self.last_track_pos = (self.x, self.y)
        self.track_distance = 20
        self.track_image = load_image('track.png', (self.size, self.size))

        self.base_image = load_image(self.BODY_IMAGE, (self.size, self.size))
        if self.base_image is None:
            self.base_image = pygame.Surface((self.size, self.size), pygame.SRCALPHA)
            self.base_image.fill(BLUE)
        self.original_turret = self.load_turret()

    def load_turret(self):
        length = int(self.size * self.TURRET_SCALE[0])
        turret = load_image('enemy_turret.png', (length, int(self.size * self.TURRET_SCALE[1])))
        if turret is None:
            turret = pygame.Surface((length, 10), pygame.SRCALPHA)
            turret.fill(RED)
        return turret

    # CẬP NHẬT: Thêm biến tracks_list vào hàm
    def move_towards_player(self, player_x, player_y, walls, player_is_hidden, tracks_list):
        current_time = game_clock.get_ticks()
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
            
        # --- CẬP NHẬT: LOGIC TẠO VỆT BÁNH XE CHO ĐỊCH ---
        if dx != 0 or dy != 0: 
            dist = math.hypot(self.x - self.last_track_pos[0], self.y - self.last_track_pos[1])
            if dist >= self.track_distance and self.track_image:
                move_angle_rad = math.atan2(dy, dx)
                move_angle_deg = math.degrees(move_angle_rad)
                tracks_list.append(TrackMark(self.x, self.y, move_angle_deg, self.track_image))
                self.last_track_pos = (self.x, self.y)

    def shoot(self, player_x, player_y, player_is_hidden):
        if player_is_hidden: return None 
        current_time = game_clock.get_ticks()
        if current_time - self.last_shot_time > self.shoot_delay:
            self.last_shot_time = current_time
            self.reveal_timer = current_time + REVEAL_DURATION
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
        current_time = game_clock.get_ticks()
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

class SniperEnemy(EnemyTank):
    SIZE = SNIPER_SIZE
    BODY_IMAGE = 'sniper_body.png'
    TURRET_SCALE = (SNIPER_TURRET_LENGTH, 0.25)

    # CẬP NHẬT: Thêm biến tracks_list vào hàm
    def move_towards_player(self, player_x, player_y, walls, player_is_hidden, tracks_list):
        current_time = game_clock.get_ticks()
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
            if dist < SNIPER_STOP_DISTANCE and not player_is_hidden:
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

        # --- CẬP NHẬT: LOGIC TẠO VỆT BÁNH XE CHO ĐỊCH BẮN TỈA ---
        if dx != 0 or dy != 0: 
            dist_track = math.hypot(self.x - self.last_track_pos[0], self.y - self.last_track_pos[1])
            if dist_track >= self.track_distance and self.track_image:
                move_angle_rad = math.atan2(dy, dx)
                move_angle_deg = math.degrees(move_angle_rad)
                tracks_list.append(TrackMark(self.x, self.y, move_angle_deg, self.track_image))
                self.last_track_pos = (self.x, self.y)

    def shoot(self, player_x, player_y, player_is_hidden):
        if player_is_hidden: return None 
        current_time = game_clock.get_ticks()
        if current_time - self.last_shot_time > self.shoot_delay:
            self.last_shot_time = current_time
            self.reveal_timer = current_time + REVEAL_DURATION
            angle_rad = math.atan2(player_y - self.y, player_x - self.x)
            return SniperBullet(self.x, self.y, angle_rad)
        return None

class KamikazeEnemy(EnemyTank):
    SIZE = KAMIKAZE_SIZE
    BODY_IMAGE = 'kamikaze_body.png'

    def load_turret(self):
        return pygame.Surface((0, 0), pygame.SRCALPHA) # Xe cảm tử không có nòng súng

    def shoot(self, player_x, player_y, player_is_hidden):
        return None
