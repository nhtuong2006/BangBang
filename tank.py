import pygame
import math
from settings import *
from bullet import Bullet, HomingBullet

class Tank:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.base_speed = PLAYER_SPEED
        self.speed = self.base_speed
        self.size = PLAYER_SIZE
        self.angle_rad = 0
        
        self.max_hp = PLAYER_MAX_HP
        self.hp = self.max_hp
        self.max_mp = PLAYER_MAX_MP
        self.mp = self.max_mp
        
        self.is_invincible = False
        self.invincible_duration = INVINCIBLE_DURATION
        self.invincible_start_time = 0
        
        self.is_hidden = False
        self.reveal_timer = 0 
        
        self.is_dashing = False
        self.dash_duration = DASH_DURATION
        self.dash_cooldown = DASH_COOLDOWN
        self.dash_cost = DASH_COST
        self.dash_start_time = 0
        self.last_dash_time = -self.dash_cooldown

        self.is_shielded = False
        self.shield_duration = SHIELD_DURATION
        self.shield_cooldown = SHIELD_COOLDOWN
        self.shield_cost = SHIELD_COST
        self.shield_start_time = 0
        self.last_shield_time = -self.shield_cooldown
        
        self.spread_cooldown = SPREAD_COOLDOWN
        self.spread_cost = SPREAD_COST
        self.last_spread_time = -self.spread_cooldown
        
        self.homing_cooldown = HOMING_COOLDOWN
        self.homing_cost = HOMING_COST
        self.last_homing_time = -self.homing_cooldown

        self.normal_shoot_cooldown = NORMAL_SHOOT_COOLDOWN
        self.last_normal_shoot_time = 0
        
        self.using_sprites = False
        try:
            raw_body = pygame.image.load('player_body.png').convert_alpha()
            # Thân xe tự động co giãn theo self.size
            self.base_image = pygame.transform.scale(raw_body, (self.size, self.size))
            
            raw_turret = pygame.image.load('player_turret.png').convert_alpha()
            # Nòng súng cũng nên co giãn tỷ lệ theo self.size
            # Ví dụ: Dài = size * 1.25, Rộng = size * 0.35
            self.original_turret = pygame.transform.scale(raw_turret, (int(self.size * 1.25), int(self.size * 0.35))) 
            self.using_sprites = True
        except FileNotFoundError:
            self.base_image = pygame.Surface((self.size, self.size), pygame.SRCALPHA)
            self.turret_image = pygame.Surface((int(self.size * 1.25), int(self.size * 0.25)), pygame.SRCALPHA)
            pygame.draw.rect(self.turret_image, RED, (0, 0, int(self.size * 1.25), int(self.size * 0.25)))
            self.original_turret = self.turret_image
            print("Không tìm thấy ảnh, dùng hình vẽ tạm.")
        # --- TÍNH NĂNG MỚI: VỆT BÁNH XE ---
        self.last_track_pos = (self.x, self.y)
        self.track_distance = 20 # Cứ đi được 20 pixel thì in 1 vệt bánh xe
        
        try:
            raw_track = pygame.image.load('track.png').convert_alpha()
            # Kích thước vệt bánh bằng với kích thước xe
            self.track_image = pygame.transform.scale(raw_track, (self.size, self.size))
        except FileNotFoundError:
            self.track_image = None

    def update_skills(self, keys):
        current_time = pygame.time.get_ticks()

        if self.is_invincible and (current_time - self.invincible_start_time >= self.invincible_duration):
            self.is_invincible = False

        if self.mp < self.max_mp:
            self.mp += PLAYER_MP_REGEN

        if keys[pygame.K_SPACE] and not self.is_dashing:
            if self.mp >= self.dash_cost and (current_time - self.last_dash_time >= self.dash_cooldown):
                self.mp -= self.dash_cost
                self.is_dashing = True
                self.dash_start_time = current_time
                self.last_dash_time = current_time
                self.speed = self.base_speed * DASH_SPEED_MULTIPLIER

        if self.is_dashing and (current_time - self.dash_start_time >= self.dash_duration):
            self.is_dashing = False
            self.speed = self.base_speed

        if keys[pygame.K_e] and not self.is_shielded:
            if self.mp >= self.shield_cost and (current_time - self.last_shield_time >= self.shield_cooldown):
                self.mp -= self.shield_cost
                self.is_shielded = True
                self.shield_start_time = current_time
                self.last_shield_time = current_time

        if self.is_shielded and (current_time - self.shield_start_time >= self.shield_duration):
            self.is_shielded = False

    def move(self, keys, walls, tracks_list):
        self.update_skills(keys)
        dx = 0
        dy = 0
        if keys[pygame.K_a] or keys[pygame.K_LEFT]: dx -= self.speed
        if keys[pygame.K_d] or keys[pygame.K_RIGHT]: dx += self.speed
        if keys[pygame.K_w] or keys[pygame.K_UP]: dy -= self.speed
        if keys[pygame.K_s] or keys[pygame.K_DOWN]: dy += self.speed
        
        half_size = self.size // 2

        self.x += dx
        self.x = max(half_size, min(self.x, MAP_WIDTH - half_size))
        rect_x = pygame.Rect(self.x - half_size, self.y - half_size, self.size, self.size)
        for wall in walls:
            if rect_x.colliderect(wall.rect):
                self.x -= dx
                break

        self.y += dy
        self.y = max(half_size, min(self.y, MAP_HEIGHT - half_size))
        rect_y = pygame.Rect(self.x - half_size, self.y - half_size, self.size, self.size)
        for wall in walls:
            if rect_y.colliderect(wall.rect):
                self.y -= dy
                break
        if dx != 0 or dy != 0: # Nếu xe có di chuyển
            # Tính quãng đường từ lần in vệt bánh trước đó
            dist = math.hypot(self.x - self.last_track_pos[0], self.y - self.last_track_pos[1])
            if dist >= self.track_distance and self.track_image:
                # Tính góc di chuyển để in vệt bánh xe cho đúng hướng
                move_angle_rad = math.atan2(dy, dx)
                move_angle_deg = math.degrees(move_angle_rad)
                
                # Tạo vệt bánh và lưu lại tọa độ mới
                from effects import TrackMark
                tracks_list.append(TrackMark(self.x, self.y, move_angle_deg, self.track_image))
                self.last_track_pos = (self.x, self.y)

    def draw_status_bars(self, surface, offset_x, offset_y):
        bar_width = self.size
        bar_height = 5
        hp_fill = (self.hp / self.max_hp) * bar_width
        mp_fill = (self.mp / self.max_mp) * bar_width
        draw_x = self.x - offset_x
        draw_y = self.y - offset_y
        
        hp_rect_outline = pygame.Rect(draw_x - self.size//2, draw_y - self.size//2 - 15, bar_width, bar_height)
        hp_rect_fill = pygame.Rect(draw_x - self.size//2, draw_y - self.size//2 - 15, hp_fill, bar_height)
        mp_rect_outline = pygame.Rect(draw_x - self.size//2, draw_y - self.size//2 - 8, bar_width, bar_height)
        mp_rect_fill = pygame.Rect(draw_x - self.size//2, draw_y - self.size//2 - 8, mp_fill, bar_height)
        
        pygame.draw.rect(surface, RED, hp_rect_outline)   
        pygame.draw.rect(surface, GREEN, hp_rect_fill)    
        pygame.draw.rect(surface, BLACK, hp_rect_outline, 1)
        pygame.draw.rect(surface, BLACK, mp_rect_outline)   
        pygame.draw.rect(surface, (0, 191, 255), mp_rect_fill)
        pygame.draw.rect(surface, BLACK, mp_rect_outline, 1)

    def draw(self, surface, offset_x, offset_y):
        draw_x = self.x - offset_x
        draw_y = self.y - offset_y
        
        if not self.using_sprites:
            current_color = GREEN
            if self.is_dashing:
                current_color = YELLOW 
            self.base_image.fill((0, 0, 0, 0)) 
            pygame.draw.rect(self.base_image, current_color, (0, 0, self.size, self.size))
            pygame.draw.rect(self.base_image, BLACK, (0, 0, self.size, 5))

        current_time = pygame.time.get_ticks()
        is_actually_hidden = self.is_hidden and (current_time > self.reveal_timer)

        if is_actually_hidden:
            self.base_image.set_alpha(100)
        else:
            self.base_image.set_alpha(255)

        base_rect = self.base_image.get_rect(center=(draw_x, draw_y))
        surface.blit(self.base_image, base_rect)
        
        if self.is_shielded:
            pygame.draw.circle(surface, (255, 255, 255), (int(draw_x), int(draw_y)), self.size + 5, 3)
        if self.is_invincible:
            pygame.draw.circle(surface, (255, 215, 0), (int(draw_x), int(draw_y)), self.size + 10, 5)

        mouse_x, mouse_y = pygame.mouse.get_pos()
        self.angle_rad = math.atan2(mouse_y - draw_y, mouse_x - draw_x)
        angle_deg = math.degrees(self.angle_rad)
        
        rotated_turret = pygame.transform.rotate(self.original_turret, -angle_deg)
        
        if is_actually_hidden:
            rotated_turret.set_alpha(100)
        else:
            rotated_turret.set_alpha(255)
            
        turret_rect = rotated_turret.get_rect(center=(draw_x, draw_y))
        surface.blit(rotated_turret, turret_rect)
        self.draw_status_bars(surface, offset_x, offset_y)
        
    def shoot(self):
        current_time = pygame.time.get_ticks()
        if current_time - self.last_normal_shoot_time >= self.normal_shoot_cooldown:
            self.last_normal_shoot_time = current_time
            self.reveal_timer = current_time + REVEAL_DURATION
            return Bullet(self.x, self.y, self.angle_rad)
        return None

    def shoot_spread(self):
        current_time = pygame.time.get_ticks()
        if self.mp >= self.spread_cost and (current_time - self.last_spread_time >= self.spread_cooldown):
            self.mp -= self.spread_cost
            self.last_spread_time = current_time
            self.reveal_timer = current_time + REVEAL_DURATION
            spread_angle = math.radians(SPREAD_ANGLE_DEG)
            return [
                Bullet(self.x, self.y, self.angle_rad),
                Bullet(self.x, self.y, self.angle_rad - spread_angle),
                Bullet(self.x, self.y, self.angle_rad + spread_angle)
            ]
        return []

    def shoot_homing(self):
        current_time = pygame.time.get_ticks()
        if self.mp >= self.homing_cost and (current_time - self.last_homing_time >= self.homing_cooldown):
            self.mp -= self.homing_cost
            self.last_homing_time = current_time
            self.reveal_timer = current_time + REVEAL_DURATION
            return HomingBullet(self.x, self.y, self.angle_rad)
        return None
