import math
import pygame
from settings import *
from game_clock import game_clock
from base_tank import BaseTank
from bullet import BossBullet, EnemyBullet, SniperBullet
from command import BOOST
from assets import shared_sprite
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
    HUNTS = False # True: luôn biết người chơi ở đâu (trừ khi họ nấp) và tự tìm chỗ bắn tới
    IMMOVABLE = False # True: xe khác không đẩy được
    MAX_SLOW = 1 # Bẫy làm chậm được tối đa bao nhiêu phần tốc độ
    SCORE = SCORE_PER_KILL

    def __init__(self, x, y):
        super().__init__(x, y)
        self.last_shot_time = game_clock.get_ticks()
        self.shoot_delay = DIFFICULTIES[DEFAULT_DIFFICULTY]["shoot_cooldown"]
        self.locked_angle = None # Khác None khi đang khóa hướng bắn (xe bắn tỉa)
        self.controller = None # Nguồn ra lệnh, Game sẽ gắn vào

    def strengthen(self, strength):
        """Mạnh lên theo đợt, gọi ngay khi vừa vào trận. strength: xem Strength trong waves.py."""
        self.max_hp = self.hp = round(self.max_hp * strength.hp)

    def knock_back(self, angle, distance):
        if not self.IMMOVABLE:
            super().knock_back(angle, distance)

    def is_rooted(self):
        """Đang phải đứng yên, AI không được cho đi."""
        return False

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

    def draw_ground_warning(self, surface, offset_x, offset_y):
        """Vùng nguy hiểm trên mặt đất, vẽ dưới mọi chiếc xe."""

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

class BossEnemy(EnemyTank):
    """Trùm cuối: hai đòn luân phiên, đòn nào cũng hiện vùng đỏ trên đất trước khi bắn.

    Đạn tính từ tâm thân xe chứ không từ trục tháp pháo: nhờ vậy vùng đỏ cân đối, và ở mọi chỗ
    người chơi đứng được đều có một ô để boss bắn tới.
    """
    KIND = "boss"
    SIZE = BOSS_SIZE
    SPEED = BOSS_SPEED
    MAX_HP = BOSS_MAX_HP
    SCORE = BOSS_SCORE
    TINT = (235, 84, 76)
    BULLET_CLASS = BossBullet
    ATTACK_RANGE = BOSS_ATTACK_RANGE
    KEEP_DISTANCE = BOSS_KEEP_DISTANCE
    CAN_RETREAT = False
    HUNTS = True
    IMMOVABLE = True
    MAX_SLOW = BOSS_MAX_SLOW

    def __init__(self, x, y):
        super().__init__(x, y)
        self.intro_until = game_clock.get_ticks() + BOSS_INTRO_TIME
        self.ready_at = self.intro_until # Lúc được bắt đầu báo trước đòn kế tiếp
        self.attack = "fan"
        self.windup_start = 0
        self.lanes = []                 # Đường bay của từng viên: (điểm đầu, điểm cuối)
        self.calls_left = [BOSS_RAGE_HP_RATIO] # Các mốc máu còn lại sẽ gọi Kamikaze

    def strengthen(self, strength):
        self.max_hp = self.hp = round(self.max_hp * strength.boss_hp)
        self.calls_left = list(strength.boss_calls)

    # --- Trạng thái ---
    def is_intro(self):
        return game_clock.get_ticks() < self.intro_until

    def is_raging(self):
        return self.hp < self.max_hp * BOSS_RAGE_HP_RATIO

    def is_rooted(self):
        return self.is_intro() or self.locked_angle is not None

    def is_concealed(self):
        return False # To quá, không bụi nào che nổi

    def can_fire(self):
        return game_clock.get_ticks() >= self.ready_at

    def take_summons(self):
        """Số Kamikaze cần gọi ngay lúc này. Mỗi mốc máu chỉ gọi đúng một lần."""
        if not self.calls_left or self.hp >= self.max_hp * self.calls_left[0]:
            return 0
        self.calls_left.pop(0)
        return BOSS_SUMMONS

    # --- Ra đòn ---
    def get_aim_origin(self):
        return (self.x, self.y)

    def get_ray_angles(self, facing):
        if self.attack == "ring":
            return [facing + 2 * math.pi * i / BOSS_RING_COUNT for i in range(BOSS_RING_COUNT)]
        return [facing + math.radians(BOSS_FAN_STEP * (i - (BOSS_FAN_COUNT - 1) / 2)) for i in range(BOSS_FAN_COUNT)]

    def get_lanes(self, walls, facing):
        """Đường bay của từng viên đạn, dừng ở bức tường đầu tiên."""
        reach = math.hypot(MAP_WIDTH, MAP_HEIGHT)
        solid = [wall.rect.inflate(2 * BULLET_RADIUS, 2 * BULLET_RADIUS) for wall in walls]
        start = (self.x, self.y)
        lanes = []
        for angle in self.get_ray_angles(facing):
            end = (self.x + math.cos(angle) * reach, self.y + math.sin(angle) * reach)
            hits = [line[0] for line in (rect.clipline(start, end) for rect in solid) if line]
            lanes.append((start, min(hits, key=lambda point: math.dist(start, point), default=end)))
        return lanes

    def fire(self, command, walls):
        now = game_clock.get_ticks()
        if not command.fire or not self.can_fire():
            self.locked_angle = None
            return []
        if self.locked_angle is None:
            self.locked_angle = self.angle_rad
            self.windup_start = now
            self.lanes = self.get_lanes(walls, self.angle_rad)
        self.angle_rad = self.locked_angle
        if now - self.windup_start < BOSS_WINDUP:
            return []

        # Người chơi có thể đứng ngay trong thân boss: đạn không được xuất hiện phía sau họ
        muzzle = min(BOSS_MUZZLE, command.aim_distance)
        bullets = []
        for angle in self.get_ray_angles(self.locked_angle):
            bullet = self.BULLET_CLASS(self.x + math.cos(angle) * muzzle, self.y + math.sin(angle) * muzzle, angle)
            bullet.shooter = self.KIND
            bullets.append(bullet)
        delay = (BOSS_ATTACK_DELAY + self.shoot_delay) * (BOSS_RAGE_SPEEDUP if self.is_raging() else 1)
        self.ready_at = self.windup_start + delay
        self.last_shot_time = now
        self.locked_angle = None
        self.attack = "ring" if self.attack == "fan" else "fan"
        return bullets

    # --- Hình ảnh ---
    def draw_ground_warning(self, surface, offset_x, offset_y):
        if self.locked_angle is None:
            return
        progress = min(1, (game_clock.get_ticks() - self.windup_start) / BOSS_WINDUP)
        overlay = shared_sprite("boss warning", build_warning_layer)
        overlay.fill((0, 0, 0, 0))
        # Cắt phần nằm xa ngoài màn hình: pygame vẫn tốn công quét qua phần đó
        near = overlay.get_rect().inflate(4 * BULLET_RADIUS, 4 * BULLET_RADIUS)
        lanes = [near.clipline(start[0] - offset_x, start[1] - offset_y, end[0] - offset_x, end[1] - offset_y)
                 for start, end in self.lanes]
        lanes = [lane for lane in lanes if lane]
        # Viền sáng, nền đỏ, rồi lõi sáng nở dần tới kín làn đúng lúc bắn
        for width, color in ((BULLET_RADIUS, (255, 90, 90)), (BULLET_RADIUS - 2, (150, 0, 16)), ((BULLET_RADIUS - 2) * progress, (240, 10, 36))):
            for start, end in lanes:
                draw_lane(overlay, start, end, width, (*color, WARNING_ALPHA))
        surface.blit(overlay, (0, 0))

    def draw_bars(self, surface, offset_x, offset_y):
        pass # Thanh máu lớn nằm ở đầu màn hình


WARNING_ALPHA = 170


def build_warning_layer():
    """Lớp vẽ tạm cho vùng đỏ. Các làn ghi đè lên nhau ở đây nên chỗ chồng nhau không đậm hơn.

    Độ mờ nằm sẵn trong từng điểm ảnh: pygame dán kiểu này nhanh hơn hẳn kiểu làm mờ cả lớp.
    """
    return pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)


def draw_lane(surface, start, end, half_width, color):
    length = math.dist(start, end)
    if length == 0 or half_width < 1:
        return
    side_x, side_y = (start[1] - end[1]) / length * half_width, (end[0] - start[0]) / length * half_width
    pygame.draw.polygon(surface, color, [(start[0] + side_x, start[1] + side_y), (end[0] + side_x, end[1] + side_y),
                                         (end[0] - side_x, end[1] - side_y), (start[0] - side_x, start[1] - side_y)])
