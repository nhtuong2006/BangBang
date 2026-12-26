import pygame
from settings import *
from game_clock import game_clock
from base_tank import BaseTank
from bullet import Bullet, SniperBullet

class EnemyTank(BaseTank):
    BODY_IMAGE = 'enemy_body.png'
    TURRET_IMAGE = 'enemy_turret.png'
    TURRET_SCALE = (ENEMY_TURRET_LENGTH, 0.3)
    BULLET_CLASS = Bullet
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
        self.controller = None # Nguồn ra lệnh, Game sẽ gắn vào

    def fire(self, command, walls):
        current_time = game_clock.get_ticks()
        if not command.fire or current_time - self.last_shot_time <= self.shoot_delay:
            return []
        return [self.shoot(command, walls)]

    def shoot(self, command, walls):
        current_time = game_clock.get_ticks()
        self.last_shot_time = current_time
        self.reveal_timer = current_time + REVEAL_DURATION
        # Khi áp sát, đầu nòng có thể vượt quá người chơi: không để đạn xuất hiện ở phía sau họ
        x, y = self.get_muzzle(walls, command.aim_distance)
        return self.BULLET_CLASS(x, y, self.angle_rad)

    def draw(self, surface, offset_x, offset_y):
        if self.is_concealed(): return
        draw_x = self.x - offset_x
        draw_y = self.y - offset_y
        self.draw_body(surface, draw_x, draw_y)
        self.draw_turret(surface, draw_x, draw_y)
        self.draw_bar(surface, draw_x, draw_y, 15, self.hp / self.max_hp, YELLOW, RED)

class SniperEnemy(EnemyTank):
    SIZE = SNIPER_SIZE
    BODY_IMAGE = 'sniper_body.png'
    TURRET_SCALE = (SNIPER_TURRET_LENGTH, 0.25)
    BULLET_CLASS = SniperBullet
    SIGHT_RANGE = SNIPER_SIGHT_RANGE
    ATTACK_RANGE = SNIPER_ATTACK_RANGE
    KEEP_DISTANCE = SNIPER_KEEP_DISTANCE
    MAX_HP = SNIPER_MAX_HP

class KamikazeEnemy(EnemyTank):
    SIZE = KAMIKAZE_SIZE
    SPEED = KAMIKAZE_SPEED
    MAX_HP = KAMIKAZE_MAX_HP
    BODY_IMAGE = 'kamikaze_body.png'
    ATTACK_RANGE = KAMIKAZE_BOOST_RANGE
    CAN_RETREAT = False
    RAMS = True

    def load_turret(self):
        return pygame.Surface((0, 0), pygame.SRCALPHA) # Xe cảm tử không có nòng súng

    def fire(self, command, walls):
        return []
