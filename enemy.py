import math
import pygame
from settings import *
from game_clock import game_clock
from base_tank import BaseTank
from bullet import EnemyBullet, SniperBullet
from command import BOOST
from ui import ENEMY_HP_COLOR

class EnemyTank(BaseTank):
    KIND = "tank" # Tên loại, dùng khi khai báo đợt và thống kê
    BODY_IMAGE = 'enemy_body.png'
    TURRET_IMAGE = 'enemy_turret.png'
    BULLET_CLASS = EnemyBullet
    # Tính cách của AI (xem ai.py)
    SIGHT_RANGE = ENEMY_SIGHT_RANGE
    ATTACK_RANGE = ENEMY_ATTACK_RANGE
    KEEP_DISTANCE = ENEMY_KEEP_DISTANCE
    CAN_RETREAT = True
    RAMS = False # True: lao vào người chơi thay vì bắn

    def __init__(self, x, y):
        super().__init__(x, y)
        self.last_shot_time = game_clock.get_ticks()
        self.shoot_delay = DIFFICULTIES[DEFAULT_DIFFICULTY]["shoot_cooldown"]
        self.locked_angle = None # Khác None khi đang khóa hướng bắn (xe bắn tỉa)
        self.controller = None # Nguồn ra lệnh, Game sẽ gắn vào

    def can_fire(self):
        return game_clock.get_ticks() - self.last_shot_time > self.shoot_delay

    def fire(self, command, walls):
        if command.fire and self.can_fire():
            return [self.shoot(command, walls)]
        return []

    def shoot(self, command, walls):
        current_time = game_clock.get_ticks()
        self.last_shot_time = current_time
        self.reveal_timer = current_time + REVEAL_DURATION
        # Khi áp sát, đầu nòng có thể vượt quá người chơi: không để đạn xuất hiện ở phía sau họ
        x, y = self.get_muzzle(walls, command.aim_distance)
        bullet = self.BULLET_CLASS(x, y, self.angle_rad)
        bullet.shooter = self.KIND
        return bullet

    def leave_track(self, move_angle_deg, tracks_list):
        if not self.is_concealed(): # Vệt bánh mới trong bụi sẽ làm lộ địch đang nấp
            super().leave_track(move_angle_deg, tracks_list)

    def draw_warning(self, surface, offset_x, offset_y, walls):
        """Dấu hiệu báo trước đòn đánh, hiện cả khi xe đang nấp trong bụi."""

    def draw(self, surface, offset_x, offset_y):
        draw_x = self.x - offset_x
        draw_y = self.y - offset_y
        alpha = int(255 * self.appear)
        self.draw_body(surface, draw_x, draw_y, alpha)
        self.draw_turret(surface, draw_x, draw_y, alpha)

    def draw_bars(self, surface, offset_x, offset_y):
        if self.appear == 1:
            self.draw_bar(surface, offset_x, offset_y, HP_BAR_OFFSET, self.hp / self.max_hp, ENEMY_HP_COLOR)

class SniperEnemy(EnemyTank):
    KIND = "sniper"
    SIZE = SNIPER_SIZE
    BODY_IMAGE = 'sniper_body.png'
    TURRET_ZOOM = SNIPER_TURRET_ZOOM
    TURRET_MOUNT = WIDE_BODY_MOUNT
    BULLET_CLASS = SniperBullet
    SIGHT_RANGE = SNIPER_SIGHT_RANGE
    ATTACK_RANGE = SNIPER_ATTACK_RANGE
    KEEP_DISTANCE = SNIPER_KEEP_DISTANCE
    MAX_HP = SNIPER_MAX_HP

    def __init__(self, x, y):
        super().__init__(x, y)
        self.aim_start_time = 0

    def fire(self, command, walls):
        """Khóa hướng và hiện tia ngắm một lúc rồi mới bắn. Ngừng ra lệnh bắn là hủy."""
        if not command.fire or not self.can_fire():
            self.locked_angle = None
            return []
        current_time = game_clock.get_ticks()
        if self.locked_angle is None:
            self.locked_angle = self.angle_rad
            self.aim_start_time = current_time
        self.angle_rad = self.locked_angle
        if current_time - self.aim_start_time < SNIPER_AIM_TIME:
            return []
        self.locked_angle = None
        return [self.shoot(command, walls)]

    def get_laser_end(self, walls):
        start = self.get_turret_pivot()
        end = (start[0] + math.cos(self.angle_rad) * SNIPER_LASER_LENGTH,
               start[1] + math.sin(self.angle_rad) * SNIPER_LASER_LENGTH)
        hits = [line[0] for line in (wall.rect.clipline(start, end) for wall in walls) if line]
        return min(hits, key=lambda point: math.dist(start, point), default=end)

    def draw_warning(self, surface, offset_x, offset_y, walls):
        if self.locked_angle is None:
            return
        end_x, end_y = self.get_laser_end(walls)
        start_x, start_y = self.get_muzzle(walls)
        pygame.draw.line(surface, RED, (start_x - offset_x, start_y - offset_y), (end_x - offset_x, end_y - offset_y), 2)

class KamikazeEnemy(EnemyTank):
    KIND = "kamikaze"
    SIZE = KAMIKAZE_SIZE
    SPEED = KAMIKAZE_SPEED
    MAX_HP = KAMIKAZE_MAX_HP
    BODY_IMAGE = 'kamikaze_body.png'
    ATTACK_RANGE = KAMIKAZE_BOOST_RANGE
    CAN_RETREAT = False
    RAMS = True

    def move(self, command, walls, tracks_list):
        self.speed = KAMIKAZE_BOOST_SPEED if BOOST in command.skills else self.SPEED
        super().move(command, walls, tracks_list)

    def draw_turret(self, surface, draw_x, draw_y, alpha=255):
        pass # Xe cảm tử không có nòng súng

    def fire(self, command, walls):
        return []
