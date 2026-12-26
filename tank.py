import pygame
import math
from settings import *
from game_clock import game_clock
from assets import Sprite, load_image
from effects import rotate_body
from base_tank import BaseTank
from bullet import Bullet, HomingBullet
from command import DASH, HOMING, SHIELD, SPREAD

class Tank(BaseTank):
    """Xe của người chơi: thêm năng lượng và các kỹ năng."""
    SIZE = PLAYER_SIZE
    SPEED = PLAYER_SPEED
    MAX_HP = PLAYER_MAX_HP
    BODY_IMAGE = 'player_body.png'
    TURRET_IMAGE = 'player_turret.png'
    TURRET_ZOOM = PLAYER_TURRET_ZOOM
    TURRET_MOUNT = WIDE_BODY_MOUNT

    is_dashing = False

    def __init__(self, x, y):
        super().__init__(x, y)
        self.base_speed = self.speed
        self.has_body_image = load_image(self.BODY_IMAGE) is not None

        self.max_mp = PLAYER_MAX_MP
        self.mp = self.max_mp

        self.is_invincible = False
        self.invincible_duration = INVINCIBLE_DURATION
        self.invincible_start_time = 0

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

    def update_skills(self, skills):
        current_time = game_clock.get_ticks()

        if self.is_invincible and (current_time - self.invincible_start_time >= self.invincible_duration):
            self.is_invincible = False

        if self.mp < self.max_mp:
            self.mp += PLAYER_MP_REGEN

        if DASH in skills and not self.is_dashing:
            if self.mp >= self.dash_cost and (current_time - self.last_dash_time >= self.dash_cooldown):
                self.mp -= self.dash_cost
                self.is_dashing = True
                self.dash_start_time = current_time
                self.last_dash_time = current_time
                self.speed = self.base_speed * DASH_SPEED_MULTIPLIER

        if self.is_dashing and (current_time - self.dash_start_time >= self.dash_duration):
            self.is_dashing = False
            self.speed = self.base_speed

        if SHIELD in skills and not self.is_shielded:
            if self.mp >= self.shield_cost and (current_time - self.last_shield_time >= self.shield_cooldown):
                self.mp -= self.shield_cost
                self.is_shielded = True
                self.shield_start_time = current_time
                self.last_shield_time = current_time

        if self.is_shielded and (current_time - self.shield_start_time >= self.shield_duration):
            self.is_shielded = False

    def move(self, command, walls, tracks_list):
        self.update_skills(command.skills)
        super().move(command, walls, tracks_list)

    def fire(self, command, walls):
        bullets = []
        if command.fire:
            bullets.append(self.shoot(walls))
        if HOMING in command.skills:
            bullets.append(self.shoot_homing(walls))
        if SPREAD in command.skills:
            bullets.extend(self.shoot_spread(walls))
        return [bullet for bullet in bullets if bullet]

    def make_fallback_body(self):
        image = super().make_fallback_body()
        image.fill(YELLOW if self.is_dashing else GREEN)
        pygame.draw.rect(image, BLACK, (0, 0, self.size, 5)) # Vạch đen đánh dấu đầu xe
        return image

    def draw(self, surface, offset_x, offset_y):
        draw_x = self.x - offset_x
        draw_y = self.y - offset_y
        alpha = CONCEALED_PLAYER_ALPHA if self.is_concealed() else 255

        if not self.has_body_image:
            self.body_sprite = Sprite(self.make_fallback_body(), rotate=rotate_body) # Đổi màu khi lướt
        self.draw_body(surface, draw_x, draw_y, alpha)
        if self.is_shielded:
            pygame.draw.circle(surface, (255, 255, 255), (int(draw_x), int(draw_y)), self.size + 5, 3)
        if self.is_invincible:
            pygame.draw.circle(surface, (255, 215, 0), (int(draw_x), int(draw_y)), self.size + 10, 5)
        self.draw_turret(surface, draw_x, draw_y, alpha)

    def draw_bars(self, surface, offset_x, offset_y):
        draw_x = self.x - offset_x
        draw_y = self.y - offset_y
        self.draw_bar(surface, draw_x, draw_y, 15, self.hp / self.max_hp, GREEN, RED)
        self.draw_bar(surface, draw_x, draw_y, 8, self.mp / self.max_mp, (0, 191, 255), BLACK)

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
