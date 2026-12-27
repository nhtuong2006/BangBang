import pygame
import math
from settings import *
from game_clock import game_clock
from assets import Sprite, load_image, recolor, shared_sprite
from effects import rotate_body
from base_tank import BaseTank
from bullet import BlastBullet, Bullet, ChargeBullet, HomingBullet, PierceBullet
from command import DASH, HOMING, SHIELD, SPREAD
from gadgets import Mine, Trap
from tanks import TANK_TYPES
from ui import MP_COLOR, get_hp_color
from upgrades import UPGRADE_TYPES

# Kỹ năng che chở kéo dài bao lâu, để giữ trần MAX_COVER
COVER_TIMES = {"shield": SHIELD_DURATION, "armor": ARMOR_DURATION, "stealth": STEALTH_DURATION}

class Tank(BaseTank):
    """Xe của người chơi: năng lượng và các kỹ năng. Chỉ số và bộ kỹ năng lấy từ TANKS trong settings.py.

    Mỗi khung hình, self.used là các kỹ năng vừa dùng và self.placed là mìn, bẫy vừa đặt; Game đọc hai
    danh sách này để phát hiệu ứng, âm thanh và đưa đồ vật vào trận.
    """
    SIZE = PLAYER_SIZE
    TURRET_IMAGE = 'player_turret.png'
    TURRET_ZOOM = PLAYER_TURRET_ZOOM

    is_dashing = False

    def __init__(self, x, y, kind=DEFAULT_TANK):
        self.kind = TANK_TYPES[kind]
        self.SPEED, self.MAX_HP = self.kind.speed, self.kind.hp
        self.BODY_IMAGE, self.TURRET_MOUNT = self.kind.body, self.kind.mount
        super().__init__(x, y)
        self.base_speed = self.speed
        self.has_body_image = load_image(self.BODY_IMAGE) is not None

        self.max_mp = PLAYER_MAX_MP
        self.mp = self.max_mp
        self.mp_regen = PLAYER_MP_REGEN
        self.upgrades = {}              # Nâng cấp đã chọn trong ván vô tận -> mấy lần, xem upgrades.py
        self.extra_side = 1             # Viên đạn thêm nằm bên nào của viên giữa

        self.is_invincible = False
        self.invincible_duration = INVINCIBLE_DURATION
        self.invincible_start_time = 0

        self.is_dashing = False
        self.dash_duration = DASH_DURATION
        self.dash_start_time = 0
        self.is_shielded = False
        self.shield_duration = SHIELD_DURATION
        self.shield_start_time = 0

        self.normal_shoot_cooldown = self.kind.cooldown
        self.last_normal_shoot_time = -self.normal_shoot_cooldown

        # Mỗi kỹ năng có ba thuộc tính: <tên>_cost, <tên>_cooldown, last_<tên>_time
        self.skills = {skill.skill: skill for skill in self.kind.skills}
        for name, skill in self.skills.items():
            setattr(self, f"{name}_cost", skill.cost)
            setattr(self, f"{name}_cooldown", skill.cooldown)
            setattr(self, f"last_{name}_time", -skill.cooldown)
        self.charges = {name: skill.charges for name, skill in self.skills.items() if skill.charges > 1}
        self.recharge_at = dict.fromkeys(self.charges, 0)

        self.used = []
        self.placed = []
        self.active_until = {}          # Kỹ năng kéo dài -> lúc hết tác dụng
        self.forced_move = None         # (vx, vy, tới lúc nào) khi đang húc hoặc bật lùi
        self.ram_hits = set()           # Những địch đã dính cú húc này
        self.repaired_at = 0
        self.charging_since = None
        self.last_skills = frozenset()

    # ------------------------------------------------------------------
    # Nâng cấp
    # ------------------------------------------------------------------
    def get_bonus(self, name):
        """Tổng tác dụng của một nâng cấp, 0 nếu chưa chọn."""
        return self.upgrades.get(name, 0) * UPGRADE_TYPES[name].step

    def add_upgrade(self, name):
        """Chọn thêm một lần. Chỉ số luôn tính lại từ số gốc của tank nên chọn trước hay sau đều như nhau."""
        self.upgrades[name] = self.upgrades.get(name, 0) + 1
        self.max_hp = round(self.kind.hp * (1 + self.get_bonus("max_hp")))
        self.max_mp = PLAYER_MAX_MP + self.get_bonus("max_mp")
        if name == "max_hp":
            self.hp += round(self.kind.hp * UPGRADE_TYPES[name].step)
        elif name == "max_mp":
            self.mp += UPGRADE_TYPES[name].step
        self.mp_regen = PLAYER_MP_REGEN * (1 + self.get_bonus("regen"))
        base_speed = self.kind.speed * (1 + self.get_bonus("speed"))
        self.speed *= base_speed / self.base_speed # Có thể đang lướt hoặc đang tích lực
        self.base_speed = base_speed
        self.normal_shoot_cooldown = self.kind.cooldown / (1 + self.get_bonus("fire_rate"))
        for skill, info in self.skills.items():
            shortest = COVER_TIMES.get(skill, 0) / MAX_COVER
            setattr(self, f"{skill}_cooldown", max(info.cooldown * (1 - self.get_bonus("cooldown")), shortest))

    def get_power(self):
        """Hệ số nhân cho mọi sát thương gây ra."""
        return 1 + self.get_bonus("damage")

    def add_extra_bullets(self, bullets, first_angle):
        """Thêm viên phụ hai bên, viên lẻ thì mỗi loạt đổi một bên. first_angle: độ lệch của viên phụ đầu tiên."""
        for i in range(self.upgrades.get("extra", 0) if bullets else 0):
            main, angle = bullets[0], math.radians(first_angle) * self.extra_side
            extra = Bullet(main.x, main.y, math.atan2(main.dy, main.dx) + angle, main.damage * EXTRA_BULLET_SHARE, main.speed)
            extra.is_extra = True
            bullets.append(extra)
            self.extra_side = -self.extra_side
        if self.upgrades.get("extra", 0) % 2 == 0:
            self.extra_side = 1
        return bullets

    # ------------------------------------------------------------------
    # Hồi chiêu, năng lượng
    # ------------------------------------------------------------------
    def get_cost(self, name):
        return getattr(self, f"{name}_cost")

    def get_cooldown(self, name):
        return getattr(self, f"{name}_cooldown")

    def get_remaining(self, name):
        """Số mili giây còn phải chờ hồi chiêu."""
        if name in self.charges:
            return 0 if self.charges[name] else max(0, self.recharge_at[name] - game_clock.get_ticks())
        return max(0, getattr(self, f"last_{name}_time") + self.get_cooldown(name) - game_clock.get_ticks())

    def try_use(self, name):
        """Trừ năng lượng và bắt đầu hồi chiêu. False nếu tank này không có kỹ năng đó hoặc chưa dùng được."""
        if name not in self.skills or self.get_remaining(name) or self.mp < self.get_cost(name):
            return False
        now = game_clock.get_ticks()
        self.mp -= self.get_cost(name)
        setattr(self, f"last_{name}_time", now)
        if name in self.charges:
            if self.charges[name] == self.skills[name].charges:
                self.recharge_at[name] = now + self.get_cooldown(name)
            self.charges[name] -= 1
        self.used.append(name)
        return True

    def is_active(self, name):
        return game_clock.get_ticks() < self.active_until.get(name, 0)

    def get_active_ratio(self, name):
        """Kỹ năng kéo dài còn lại bao nhiêu phần, để HUD vẽ."""
        if not self.is_active(name):
            return 0
        started = getattr(self, f"last_{name}_time")
        return (self.active_until[name] - game_clock.get_ticks()) / (self.active_until[name] - started)

    def get_charge(self):
        """Phát tích lực đã đầy bao nhiêu, từ 0 tới 1. None khi không tích."""
        if self.charging_since is None:
            return None
        return min(1, (game_clock.get_ticks() - self.charging_since) / CHARGE_TIME)

    def get_damage_factor(self):
        factor = ARMOR_DAMAGE_FACTOR if self.is_active("armor") else 1
        return factor * (1 - self.get_bonus("toughness"))

    def is_ramming(self):
        return self.forced_move is not None and "ram" in self.skills

    def is_concealed(self):
        return super().is_concealed() or self.is_active("stealth")

    def take_placed(self):
        placed, self.placed = self.placed, []
        return placed

    # ------------------------------------------------------------------
    # Mỗi khung hình
    # ------------------------------------------------------------------
    def update(self, command, walls, tracks_list):
        self.used = []
        bullets = super().update(command, walls, tracks_list)
        self.last_skills = command.skills
        return bullets

    def update_skills(self, command):
        skills = command.skills
        current_time = game_clock.get_ticks()

        if self.is_invincible and (current_time - self.invincible_start_time >= self.invincible_duration):
            self.is_invincible = False

        if self.mp < self.max_mp:
            self.mp += self.mp_regen

        for name in self.charges:
            if self.charges[name] < self.skills[name].charges and current_time >= self.recharge_at[name]:
                self.charges[name] += 1
                self.recharge_at[name] += self.get_cooldown(name)

        if DASH in skills and not self.is_dashing and self.try_use(DASH):
            self.start_dash()
        # Giữ phím không được tiêu luôn lần lướt thứ hai
        if "dash2" in skills and "dash2" not in self.last_skills and self.try_use("dash2"):
            self.start_dash()
        if self.is_dashing and (current_time - self.dash_start_time >= self.dash_duration):
            self.is_dashing = False
            self.speed = self.base_speed

        if SHIELD in skills and not self.is_shielded and self.try_use(SHIELD):
            self.is_shielded = True
            self.shield_start_time = current_time
        if self.is_shielded and (current_time - self.shield_start_time >= self.shield_duration):
            self.is_shielded = False

        if "ram" in skills and self.try_use("ram"):
            self.ram_hits = set()
            self.start_forced_move(self.angle_rad, RAM_DISTANCE, RAM_DURATION)
        if "leap" in skills and self.try_use("leap"):
            self.start_forced_move(self.angle_rad + math.pi, LEAP_DISTANCE, LEAP_DURATION)
        for name, duration in (("armor", ARMOR_DURATION), ("repair", REPAIR_DURATION), ("stealth", STEALTH_DURATION), ("rapid", RAPID_DURATION)):
            if name in skills and self.try_use(name):
                self.active_until[name] = current_time + duration
                self.repaired_at = current_time if name == "repair" else self.repaired_at
        if "mine" in skills and self.try_use("mine"):
            self.placed.append(Mine(self.x, self.y))
        if "trap" in skills and self.try_use("trap"):
            self.placed.append(Trap(self.x, self.y))
        self.update_repair(current_time)

    def start_dash(self):
        self.is_dashing = True
        self.dash_start_time = game_clock.get_ticks()
        self.speed = self.base_speed * DASH_SPEED_MULTIPLIER

    def start_forced_move(self, angle, distance, duration):
        speed = distance / (duration * FPS / 1000)
        self.forced_move = (math.cos(angle) * speed, math.sin(angle) * speed, game_clock.get_ticks() + duration)

    def update_repair(self, now):
        end = self.active_until.get("repair", 0)
        if self.repaired_at < end and self.hp > 0:
            step = min(now, end) - self.repaired_at
            self.repaired_at += step
            self.hp = min(self.max_hp, round(self.hp + REPAIR_AMOUNT * step / REPAIR_DURATION, 6))

    def move(self, command, walls, tracks_list):
        self.update_skills(command)
        if self.forced_move:
            vx, vy, until = self.forced_move
            if game_clock.get_ticks() < until:
                self.push(vx, vy, walls)
                if self.is_ramming(): # Húc thì thân xe quay theo, bật lùi thì vẫn hướng về phía địch
                    self.body_angle = math.degrees(math.atan2(vy, vx))
                return
            self.forced_move = None
        super().move(command, walls, tracks_list)

    # ------------------------------------------------------------------
    # Bắn
    # ------------------------------------------------------------------
    def fire(self, command, walls):
        bullets = []
        if command.fire and self.charging_since is None:
            shot = self.shoot(walls)
            bullets.extend(self.add_extra_bullets([shot] if shot else [], EXTRA_BULLET_ANGLE))
        if HOMING in command.skills:
            bullets.append(self.shoot_homing(walls))
        if SPREAD in command.skills:
            bullets.extend(self.add_extra_bullets(self.shoot_spread(walls), 2 * SPREAD_ANGLE_DEG))
        if "blast" in command.skills:
            bullets.append(self.shoot_skill("blast", BlastBullet, walls))
        if "pierce" in command.skills:
            bullets.append(self.shoot_skill("pierce", PierceBullet, walls))
        bullets.append(self.shoot_charge(command, walls))
        bullets = [bullet for bullet in bullets if bullet]
        if self.upgrades.get("bullet_speed"):
            for bullet in bullets:
                bullet.speed_up(1 + self.get_bonus("bullet_speed"))
        return bullets

    def reveal(self):
        """Vừa bắn: lộ vị trí trong bụi cỏ, và hết tàng hình."""
        self.reveal_timer = game_clock.get_ticks() + REVEAL_DURATION
        self.active_until.pop("stealth", None)

    def shoot(self, walls=()):
        current_time = game_clock.get_ticks()
        cooldown = self.normal_shoot_cooldown * (RAPID_COOLDOWN_FACTOR if self.is_active("rapid") else 1)
        if current_time - self.last_normal_shoot_time >= cooldown:
            self.last_normal_shoot_time = current_time
            self.reveal()
            return Bullet(*self.get_muzzle(walls), self.angle_rad, self.kind.damage, self.kind.bullet_speed)
        return None

    def shoot_spread(self, walls=()):
        if not self.try_use(SPREAD):
            return []
        self.reveal()
        spread_angle = math.radians(SPREAD_ANGLE_DEG)
        x, y = self.get_muzzle(walls)
        return [Bullet(x, y, self.angle_rad), Bullet(x, y, self.angle_rad - spread_angle), Bullet(x, y, self.angle_rad + spread_angle)]

    def shoot_homing(self, walls=()):
        return self.shoot_skill(HOMING, HomingBullet, walls)

    def shoot_skill(self, name, bullet_class, walls):
        if not self.try_use(name):
            return None
        self.reveal()
        return bullet_class(*self.get_muzzle(walls), self.angle_rad)

    def shoot_charge(self, command, walls):
        """Bấm thì bắt đầu tích, thả ra thì bắn. Trong lúc tích đi chậm và không bắn thường."""
        if self.charging_since is None:
            if "charge" not in command.skills or not self.try_use("charge"):
                return None
            self.charging_since = game_clock.get_ticks()
            self.speed = self.base_speed * CHARGE_SPEED_FACTOR
        if "charge" in command.held:
            return None
        power = self.get_charge()
        self.charging_since = None
        self.speed = self.base_speed
        self.last_charge_time = game_clock.get_ticks() # Hồi chiêu tính từ lúc bắn
        self.reveal()
        return ChargeBullet(*self.get_muzzle(walls), self.angle_rad, power)

    # ------------------------------------------------------------------
    # Hình ảnh
    # ------------------------------------------------------------------
    def make_fallback_body(self):
        image = super().make_fallback_body()
        image.fill(YELLOW if self.is_dashing else GREEN)
        pygame.draw.rect(image, BLACK, (0, 0, self.size, 5)) # Vạch đen đánh dấu đầu xe
        return image

    def load_body(self):
        def create():
            side = round(self.size * self.kind.zoom)
            image = load_image(self.kind.body, (side, side))
            if image is None:
                image = self.make_fallback_body()
            elif self.kind.ramp:
                image = recolor(image, self.kind.ramp)
            return Sprite(add_plates(image, self.kind.ramp) if self.kind.plates else image, rotate=rotate_body)
        return shared_sprite(("player body", self.kind.id, self.size), create)

    def load_turret(self):
        if self.kind.ramp is None:
            return super().load_turret()
        plain = super().load_turret()
        return shared_sprite(("player turret", self.kind.id, self.size), lambda: Sprite(recolor(plain.image, self.kind.ramp), plain.pivot))

    def draw(self, surface, offset_x, offset_y):
        draw_x = self.x - offset_x
        draw_y = self.y - offset_y
        alpha = STEALTH_ALPHA if self.is_active("stealth") else CONCEALED_PLAYER_ALPHA if self.is_concealed() else 255

        if not self.has_body_image:
            self.body_sprite = Sprite(self.make_fallback_body(), rotate=rotate_body) # Đổi màu khi lướt
        self.draw_body(surface, draw_x, draw_y, alpha)
        self.draw_turret(surface, draw_x, draw_y, alpha)

    def draw_bars(self, surface, offset_x, offset_y):
        self.draw_bar(surface, offset_x, offset_y, HP_BAR_OFFSET, self.hp / self.max_hp, get_hp_color(self))
        self.draw_bar(surface, offset_x, offset_y, MP_BAR_OFFSET, self.mp / self.max_mp, MP_COLOR)


def add_plates(image, ramp):
    """Vẽ thêm tấm giáp hai bên và lưỡi húc ở đầu xe lên ảnh thân (đầu xe hướng lên trên)."""
    scale = 4
    width, height = image.get_size()
    big = pygame.transform.smoothscale(image, (width * scale, height * scale))
    dark, middle, light = ramp[0], ramp[1], ramp[2]
    w, h = width * scale, height * scale

    def plate(points, color):
        points = [(x * w, y * h) for x, y in points]
        pygame.draw.polygon(big, color, points)
        pygame.draw.polygon(big, dark, points, 6)

    for side in (0, 1):
        flip = (lambda x: x) if side == 0 else (lambda x: 1 - x)
        for top in (0.27, 0.46, 0.65):
            plate([(flip(0.1), top + 0.02), (flip(0.22), top), (flip(0.22), top + 0.17), (flip(0.1), top + 0.15)], middle)
            pygame.draw.circle(big, light, (flip(0.16) * w, (top + 0.085) * h), 0.016 * w)
    plate([(0.12, 0.13), (0.5, 0.005), (0.88, 0.13), (0.88, 0.2), (0.5, 0.1), (0.12, 0.2)], light)
    return pygame.transform.smoothscale(big, (width, height))
