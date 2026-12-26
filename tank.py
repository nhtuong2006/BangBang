import pygame
import math
from settings import *
from game_clock import game_clock
from bullet import Bullet, HomingBullet, muzzle_position
from assets import load_image
from effects import TrackMark, rotate_body, turn_towards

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
        self.last_normal_shoot_time = -self.normal_shoot_cooldown
        
        # Thân xe và nòng súng co giãn theo self.size
        turret_length = int(self.size * PLAYER_TURRET_LENGTH)
        self.base_image = load_image('player_body.png', (self.size, self.size))
        self.original_turret = load_image('player_turret.png', (turret_length, int(self.size * 0.35)))
        self.using_sprites = self.base_image is not None
        if self.base_image is None:
            self.base_image = pygame.Surface((self.size, self.size), pygame.SRCALPHA)
        if self.original_turret is None:
            self.original_turret = pygame.Surface((turret_length, int(self.size * 0.25)), pygame.SRCALPHA)
            self.original_turret.fill(RED)

        # Vệt bánh xe
        self.body_angle = -90 # Hướng thân xe theo độ, ban đầu hướng lên
        self.last_track_pos = (self.x, self.y)
        self.track_distance = 20 # Cứ đi được 20 pixel thì in 1 vệt bánh xe
        self.track_image = load_image('track.png', (self.size, self.size))

    def update_skills(self, keys):
        current_time = game_clock.get_ticks()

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
        if keys[pygame.K_a] or keys[pygame.K_LEFT]: dx -= 1
        if keys[pygame.K_d] or keys[pygame.K_RIGHT]: dx += 1
        if keys[pygame.K_w] or keys[pygame.K_UP]: dy -= 1
        if keys[pygame.K_s] or keys[pygame.K_DOWN]: dy += 1

        # Chuẩn hóa để đi chéo không nhanh hơn đi thẳng
        length = math.hypot(dx, dy)
        if length > 0:
            dx = dx / length * self.speed
            dy = dy / length * self.speed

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
            self.body_angle = turn_towards(self.body_angle, math.degrees(math.atan2(dy, dx)), BODY_TURN_SPEED)
            # Tính quãng đường từ lần in vệt bánh trước đó
            dist = math.hypot(self.x - self.last_track_pos[0], self.y - self.last_track_pos[1])
            if dist >= self.track_distance and self.track_image:
                # Tính góc di chuyển để in vệt bánh xe cho đúng hướng
                move_angle_rad = math.atan2(dy, dx)
                move_angle_deg = math.degrees(move_angle_rad)
                
                # Tạo vệt bánh và lưu lại tọa độ mới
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

        current_time = game_clock.get_ticks()
        is_actually_hidden = self.is_hidden and (current_time > self.reveal_timer)

        body = rotate_body(self.base_image, self.body_angle)
        body.set_alpha(100 if is_actually_hidden else 255)
        surface.blit(body, body.get_rect(center=(draw_x, draw_y)))
        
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
        
    def get_muzzle(self, walls):
        return muzzle_position(self.x, self.y, self.angle_rad, self.size * PLAYER_TURRET_LENGTH / 2, walls)

    def shoot(self, walls=()):
        current_time = game_clock.get_ticks()
        if current_time - self.last_normal_shoot_time >= self.normal_shoot_cooldown:
            self.last_normal_shoot_time = current_time
            self.reveal_timer = current_time + REVEAL_DURATION
            return Bullet(*self.get_muzzle(walls), self.angle_rad)
        return None

    def shoot_spread(self, walls=()):
        current_time = game_clock.get_ticks()
        if self.mp >= self.spread_cost and (current_time - self.last_spread_time >= self.spread_cooldown):
            self.mp -= self.spread_cost
            self.last_spread_time = current_time
            self.reveal_timer = current_time + REVEAL_DURATION
            spread_angle = math.radians(SPREAD_ANGLE_DEG)
            x, y = self.get_muzzle(walls)
            return [
                Bullet(x, y, self.angle_rad),
                Bullet(x, y, self.angle_rad - spread_angle),
                Bullet(x, y, self.angle_rad + spread_angle)
            ]
        return []

    def shoot_homing(self, walls=()):
        current_time = game_clock.get_ticks()
        if self.mp >= self.homing_cost and (current_time - self.last_homing_time >= self.homing_cooldown):
            self.mp -= self.homing_cost
            self.last_homing_time = current_time
            self.reveal_timer = current_time + REVEAL_DURATION
            return HomingBullet(*self.get_muzzle(walls), self.angle_rad)
        return None
