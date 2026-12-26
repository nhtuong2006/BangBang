"""Hiệu ứng thuần hình ảnh: hạt, khói, vết cháy, chớp lửa, giật nòng, chớp trắng, bóng mờ, rung.

Game chỉ báo sự kiện (shot, wall_hit, tank_hit, explosion...). Lớp này có đồng hồ và bộ ngẫu
nhiên riêng nên không bao giờ làm thay đổi diễn biến ván đấu.
"""
import math
import random
import pygame
from settings import *
from assets import Sprite, make_glow, shared_sprite
from ui import get_outlined_text

SPARK, SMOKE, DEBRIS, TWINKLE = "spark", "smoke", "debris", "twinkle"

FLASH_TIME = 80
RECOIL_TIME = 140
HIT_FLASH_TIME = 110
GHOST_TIME = 260
GHOST_INTERVAL = 35
SMOKE_INTERVAL = 90
SHAKE_TIME = 260
MUZZLE_GLOW = (46, (255, 170, 70))
SPARK_GLOW = (10, (170, 105, 30))
PUFF_STEP = 6
EDGE_DEPTH = 120
RING_TIME = 340
RING_STEPS = 10
AURA_INTERVAL = 45
# Kỹ năng -> (bán kính, màu) của vòng sáng lúc vừa bấm
SKILL_RINGS = {"armor": (74, (206, 220, 232)), "repair": (70, (112, 236, 134)), "stealth": (86, (170, 196, 255)), "rapid": (70, (255, 160, 80)),
               "mine": (40, (255, 120, 100)), "trap": (TRAP_RADIUS, (130, 240, 226))}


class Particle:
    __slots__ = ("kind", "x", "y", "vx", "vy", "age", "life", "size", "color", "angle", "spin")

    def __init__(self, kind, x, y, vx, vy, life, size, color, angle=0.0, spin=0.0):
        self.kind = kind
        self.x, self.y = x, y
        self.vx, self.vy = vx, vy       # Pixel mỗi giây
        self.age, self.life = 0, life   # Mili giây
        self.size = size
        self.color = color
        self.angle, self.spin = angle, spin


class Popup:
    """Một dòng chữ ngắn bay lên rồi tan."""
    __slots__ = ("x", "y", "text", "color", "size", "started")

    def __init__(self, x, y, text, color, size, started):
        self.x, self.y = x, y
        self.text, self.color, self.size = text, color, size
        self.started = started


class Effects:
    def __init__(self):
        self.rng = random.Random()
        self.clear()

    def clear(self):
        self.time = 0
        self.particles = []
        self.scorches = []      # (x, y, góc, lúc bắt đầu)
        self.flashes = []       # (x, y, góc, lúc bắt đầu)
        self.ghosts = []        # (x, y, hàm vẽ, lúc bắt đầu)
        self.next_ghost_time = 0
        self.next_smoke_time = 0
        self.fired_at = {}      # tank -> lúc vừa bắn
        self.hit_at = {}        # tank -> lúc vừa trúng đạn
        self.popups = []
        self.rings = []         # (x, y, bán kính, màu, lúc bắt đầu)
        self.next_aura_time = 0
        self.spawned_at = {}    # tank -> lúc vừa xuất hiện
        self.shake_power = 0
        self.shake_started = 0
        self.hurt_at = None
        self.hurt_angle = None

    # ------------------------------------------------------------------
    # Sự kiện do Game báo
    # ------------------------------------------------------------------
    def shot(self, tank, bullet):
        self.flashes.append((bullet.x, bullet.y, math.degrees(tank.angle_rad), self.time))
        self.fired_at[tank] = self.time

    def tank_hit(self, tank):
        self.hit_at[tank] = self.time

    def wall_hit(self, bullet, walls):
        """Tia lửa bắn ngược lại từ mặt tường, chỗ gần viên đạn nhất."""
        def surface_point(wall):
            return (max(wall.rect.left, min(bullet.x, wall.rect.right)),
                    max(wall.rect.top, min(bullet.y, wall.rect.bottom)))

        points = [surface_point(wall) for wall in walls]
        if not points:
            return
        x, y = min(points, key=lambda point: math.dist(point, (bullet.x, bullet.y)))
        if math.dist((x, y), (bullet.x, bullet.y)) > 2 * bullet.radius:
            return # Đạn bay ra ngoài map chứ không trúng tường
        back = math.atan2(-bullet.dy, -bullet.dx)
        for _ in range(9):
            self.throw(SPARK, x, y, back + self.rng.uniform(-1.1, 1.1), (90, 320), (140, 320), (3, 4), (255, 238, 170))
        for _ in range(3):
            self.throw(SMOKE, x, y, back + self.rng.uniform(-0.8, 0.8), (10, 40), (260, 460), (14, 22), None)

    def explosion(self, x, y):
        turn = lambda: self.rng.uniform(0, 2 * math.pi)
        self.scorches.append((x, y, self.rng.randrange(360), self.time))
        del self.scorches[:-MAX_SCORCHES]
        for _ in range(9):
            self.throw(SMOKE, x + self.rng.uniform(-26, 26), y + self.rng.uniform(-26, 26),
                       turn(), (20, 90), (900, 1900), (66, 120), None)
        for _ in range(12):
            self.throw(DEBRIS, x, y, turn(), (90, 300), (450, 950), (4, 8), self.rng.choice([(52, 48, 44), (88, 80, 70), (120, 62, 34)]))
        for _ in range(14):
            self.throw(SPARK, x, y, turn(), (160, 460), (220, 520), (3, 5), (255, 214, 120))
        self.add_shake(SHAKE_EXPLOSION)

    def dash_trail(self, tank):
        """Để lại một bóng mờ của xe sau mỗi quãng thời gian ngắn."""
        if self.time >= self.next_ghost_time:
            self.next_ghost_time = self.time + GHOST_INTERVAL
            self.ghosts.append((tank.x, tank.y, tank.body_sprite, tank.body_angle, self.time))

    def ring(self, x, y, radius, color):
        """Vòng sáng loang ra tới đúng bán kính tác dụng."""
        self.rings.append((x, y, radius, color, self.time))

    def skill_used(self, tank, skill):
        """Lúc vừa bấm một kỹ năng của tank mới."""
        if skill in SKILL_RINGS:
            self.ring(tank.x, tank.y, *SKILL_RINGS[skill])
        if skill in ("ram", "leap"): # Bụi tung lên ở chỗ vừa rời đi
            for _ in range(7):
                self.throw(SMOKE, tank.x, tank.y, self.rng.uniform(0, 2 * math.pi), (30, 120), (350, 700), (30, 58), None)

    def skill_aura(self, tank):
        """Hạt bay ra từ xe trong lúc kỹ năng còn tác dụng."""
        if self.time < self.next_aura_time:
            return
        self.next_aura_time = self.time + AURA_INTERVAL
        reach = tank.size / 2
        if tank.is_active("repair"):
            self.throw(TWINKLE, tank.x + self.rng.uniform(-reach, reach), tank.y + self.rng.uniform(-reach, reach),
                       -math.pi / 2, (40, 90), (400, 700), (3, 5), (110, 240, 130))
        if tank.is_active("rapid"):
            back = math.radians(tank.body_angle) + math.pi
            self.throw(SPARK, tank.x + math.cos(back) * reach, tank.y + math.sin(back) * reach,
                       back + self.rng.uniform(-0.5, 0.5), (80, 220), (180, 360), (3, 5), (255, 170, 80))
        if tank.is_ramming():
            front = math.radians(tank.body_angle)
            for side in (-0.9, 0.9):
                self.throw(SPARK, tank.x + math.cos(front) * reach, tank.y + math.sin(front) * reach,
                           front + math.pi + side, (120, 300), (160, 300), (3, 5), (255, 214, 130))

    def smoke(self, tank):
        """Khói bốc lên từ thân xe hỏng nặng."""
        if self.time >= self.next_smoke_time:
            self.next_smoke_time = self.time + SMOKE_INTERVAL
            reach = tank.size / 5
            self.throw(SMOKE, tank.x + self.rng.uniform(-reach, reach), tank.y + self.rng.uniform(-reach, reach),
                       -math.pi / 2 + self.rng.uniform(-0.6, 0.6), (40, 110), (800, 1500), (44, 84), None)

    def popup(self, x, y, text, color, size=20):
        self.popups.append(Popup(x + self.rng.uniform(-10, 10), y, text, color, size, self.time))
        del self.popups[:-MAX_POPUPS]

    def damage_number(self, tank, text, color):
        """Số sát thương, bắt đầu từ phía trên thanh máu để không che thanh."""
        self.popup(tank.x, tank.y - tank.size / 2 - HP_BAR_OFFSET - 14, text, color)

    def pickup(self, x, y, text, color, below=False):
        """Nhặt được vật phẩm: chữ bay lên cùng một vòng hạt sáng. below: chữ nằm dưới xe, nhường chỗ cho chữ báo đợt."""
        offset = PLAYER_SIZE / 2 + 60 if below else -PLAYER_SIZE / 2 - HP_BAR_OFFSET - 14
        self.popup(x, y + offset, text, tuple(min(255, c + 60) for c in color), 22)
        for i in range(16):
            self.throw(TWINKLE, x, y, 2 * math.pi * i / 16 + self.rng.uniform(-0.2, 0.2), (70, 230), (380, 760), (3, 5), color)

    def spawned(self, tank):
        self.spawned_at[tank] = self.time

    def hurt(self, source_angle=None):
        """Người chơi vừa mất máu, đòn đánh tới từ hướng source_angle (None = không rõ hướng)."""
        self.hurt_at = self.time
        self.hurt_angle = source_angle

    def add_shake(self, power):
        self.shake_power = max(power, self._shake_left())
        self.shake_started = self.time

    def throw(self, kind, x, y, angle, speed, life, size, color):
        if len(self.particles) >= MAX_PARTICLES:
            self.particles.pop(0) # Bỏ hạt cũ nhất
        rng = self.rng
        velocity = rng.uniform(*speed)
        self.particles.append(Particle(kind, x, y, math.cos(angle) * velocity, math.sin(angle) * velocity,
                                       rng.uniform(*life), rng.uniform(*size), color,
                                       rng.uniform(0, 360), rng.uniform(-500, 500)))

    # ------------------------------------------------------------------
    def update(self, dt):
        self.time += dt
        seconds = dt / 1000
        for p in self.particles:
            p.age += dt
            p.x += p.vx * seconds
            p.y += p.vy * seconds
            drag = max(0.0, 1 - (2.2 if p.kind == SMOKE else 3.2) * seconds)
            p.vx *= drag
            p.vy *= drag
            p.angle += p.spin * seconds
        self.particles = [p for p in self.particles if p.age < p.life]
        self.scorches = [s for s in self.scorches if self.time - s[-1] < SCORCH_DURATION]
        self.flashes = [f for f in self.flashes if self.time - f[-1] < FLASH_TIME]
        self.ghosts = [g for g in self.ghosts if self.time - g[-1] < GHOST_TIME]
        self.fired_at = {tank: t for tank, t in self.fired_at.items() if self.time - t < RECOIL_TIME}
        self.rings = [r for r in self.rings if self.time - r[-1] < RING_TIME]
        self.popups = [p for p in self.popups if self.time - p.started < POPUP_TIME]
        self.spawned_at = {tank: t for tank, t in self.spawned_at.items() if self.time - t < SPAWN_FADE_TIME}
        self.hit_at = {tank: t for tank, t in self.hit_at.items() if self.time - t < HIT_FLASH_TIME}

    def _left(self, started, duration):
        """Phần thời gian còn lại, từ 1 giảm về 0."""
        return max(0.0, 1 - (self.time - started) / duration)

    def get_recoil(self, tank):
        """Nòng súng đang lùi bao nhiêu pixel."""
        return RECOIL_DISTANCE * self._left(self.fired_at[tank], RECOIL_TIME) if tank in self.fired_at else 0

    def get_hit_flash(self, tank):
        """Độ trắng (0-255) của xe vừa trúng đạn."""
        return int(210 * self._left(self.hit_at[tank], HIT_FLASH_TIME)) if tank in self.hit_at else 0

    def get_appear(self, tank):
        """Xe đã hiện rõ bao nhiêu: từ 0 lúc mới xuất hiện tới 1."""
        return 1 - self._left(self.spawned_at[tank], SPAWN_FADE_TIME) if tank in self.spawned_at else 1

    def _shake_left(self):
        return self.shake_power * self._left(self.shake_started, SHAKE_TIME)

    def get_shake(self):
        """Độ lệch của khung hình. Tính từ đồng hồ nên đứng yên khi tạm dừng."""
        power = self._shake_left() if SCREEN_SHAKE else 0
        if power <= 0:
            return (0, 0)
        return (power * math.sin(self.time * 0.083 + 1), power * math.cos(self.time * 0.107))

    def get_edge_alphas(self, low_hp):
        """Độ đậm của viền đỏ ở bốn cạnh màn hình: (trái, trên, phải, dưới)."""
        flash = self._left(self.hurt_at, HURT_FLASH_TIME) if self.hurt_at is not None else 0
        pulse = 85 + 45 * math.sin(2 * math.pi * self.time / 1000) if low_hp else 0
        alphas = []
        for side_x, side_y in ((-1, 0), (0, -1), (1, 0), (0, 1)):
            weight = 0.6
            if self.hurt_angle is not None:
                facing = math.cos(self.hurt_angle) * side_x + math.sin(self.hurt_angle) * side_y
                weight = 0.3 + 0.7 * max(0, facing)
            alphas.append(int(max(255 * flash * weight, pulse)))
        return tuple(alphas)

    # ------------------------------------------------------------------
    # Vẽ, Renderer gọi theo từng lớp
    # ------------------------------------------------------------------
    def draw_scorches(self, surface, camera_x, camera_y):
        sprite = shared_sprite("scorch", _build_scorch)
        view = surface.get_rect().inflate(200, 200)
        for x, y, angle, started in self.scorches:
            if not view.collidepoint(x - camera_x, y - camera_y):
                continue
            alpha = int(175 * min(1, 2 * self._left(started, SCORCH_DURATION)))
            sprite.draw(surface, x - camera_x, y - camera_y, angle, alpha)

    def draw_ghosts(self, surface, camera_x, camera_y):
        for x, y, sprite, angle, started in self.ghosts:
            sprite.draw_tinted(surface, x - camera_x, y - camera_y, angle, (150, 215, 255), int(80 * self._left(started, GHOST_TIME)))

    def draw_rings(self, surface, camera_x, camera_y):
        for x, y, radius, color, started in self.rings:
            left = self._left(started, RING_TIME)
            step = math.ceil((1 - left ** 2) * RING_STEPS) or 1 # Loang nhanh lúc đầu
            image = _get_ring(round(radius * step / RING_STEPS), color)
            image.set_alpha(int(255 * min(1, 1.6 * left)))
            surface.blit(image, image.get_rect(center=(round(x - camera_x), round(y - camera_y))))

    def draw_flashes(self, surface, camera_x, camera_y):
        sprite = shared_sprite("muzzle flash", _build_muzzle_flash)
        glow = make_glow(*MUZZLE_GLOW)
        for x, y, angle, started in self.flashes:
            x, y = x - camera_x, y - camera_y
            surface.blit(glow, glow.get_rect(center=(x, y)), special_flags=pygame.BLEND_RGB_ADD)
            sprite.draw(surface, x, y, angle, int(255 * self._left(started, FLASH_TIME) ** 0.5))

    def draw_popups(self, surface, camera_x, camera_y):
        for p in self.popups:
            left = self._left(p.started, POPUP_TIME)
            image = get_outlined_text(p.text, p.size, p.color)
            image.set_alpha(int(255 * min(1, 2.5 * left)))
            rise = 46 * (1 - left ** 2) # Bay nhanh lúc đầu rồi chậm lại
            surface.blit(image, image.get_rect(center=(round(p.x - camera_x), round(p.y - camera_y - rise))))

    def draw_edges(self, surface, low_hp):
        """Viền đỏ quanh màn hình khi vừa trúng đạn hoặc sắp hết máu."""
        for side, alpha in enumerate(self.get_edge_alphas(low_hp)):
            if alpha > 0:
                strip = _get_edge(side)
                strip.set_alpha(alpha)
                surface.blit(strip, (WIDTH - EDGE_DEPTH if side == 2 else 0, HEIGHT - EDGE_DEPTH if side == 3 else 0))

    def draw_particles(self, surface, camera_x, camera_y):
        view = surface.get_rect().inflate(120, 120)
        for p in self.particles:
            x, y = p.x - camera_x, p.y - camera_y
            if not view.collidepoint(x, y):
                continue
            left = 1 - p.age / p.life
            if p.kind == SMOKE:
                puff = _get_puff(p.size * (1.35 - 0.6 * left))
                # Hiện dần lúc đầu để không che mất quả cầu lửa, rồi tan từ từ
                puff.set_alpha(int(235 * min(1, (3.2 * (1 - left)) ** 2) * left))
                surface.blit(puff, puff.get_rect(center=(x, y)))
            elif p.kind == DEBRIS:
                angle, size = math.radians(p.angle), p.size * (0.5 + 0.5 * left)
                corners = [(x + math.cos(angle + a) * size, y + math.sin(angle + a) * size) for a in (0, 1.9, 3.4, 4.9)]
                pygame.draw.polygon(surface, p.color, corners)
            elif p.kind == TWINKLE:
                glow = make_glow(12, p.color)
                surface.blit(glow, glow.get_rect(center=(x, y)), special_flags=pygame.BLEND_RGB_ADD)
                pygame.draw.circle(surface, WHITE, (x, y), max(1, p.size * left * 0.7))
            else:
                # Vệt sáng kéo dài theo hướng bay, ngắn và tối dần
                glow = make_glow(*SPARK_GLOW)
                surface.blit(glow, glow.get_rect(center=(x, y)), special_flags=pygame.BLEND_RGB_ADD)
                color = [int(c * min(1, 0.45 + left)) for c in p.color]
                tail = 0.028
                pygame.draw.line(surface, color, (x, y), (x - p.vx * tail, y - p.vy * tail), max(1, round(p.size * left)))


# ----------------------------------------------------------------------
# Ảnh dựng sẵn bằng code
# ----------------------------------------------------------------------
def prepare():
    """Dựng trước mọi ảnh hiệu ứng để vụ nổ đầu tiên không làm khựng game."""
    shared_sprite("scorch", _build_scorch)
    shared_sprite("muzzle flash", _build_muzzle_flash)
    make_glow(*MUZZLE_GLOW)
    make_glow(*SPARK_GLOW)
    for side in range(4):
        _get_edge(side)
    for size in range(PUFF_STEP, 174, PUFF_STEP):
        _get_puff(size)


def _get_ring(radius, color):
    def create():
        size = 2 * radius + 8
        image = pygame.Surface((size, size), pygame.SRCALPHA)
        for width, alpha in ((8, 70), (5, 150), (2, 255)): # Đậm ở giữa nét, mờ ra hai bên
            pygame.draw.circle(image, (*color, alpha), (size // 2, size // 2), radius + width // 2, width)
        return image
    return shared_sprite(("ring", radius, color), create)


def _get_edge(side):
    """Dải đỏ đậm ở mép và tan dần vào trong. side: 0 trái, 1 trên, 2 phải, 3 dưới."""
    def create():
        upright = side % 2 == 0
        strip = pygame.Surface((EDGE_DEPTH, HEIGHT) if upright else (WIDTH, EDGE_DEPTH), pygame.SRCALPHA)
        for i in range(EDGE_DEPTH):
            color = (225, 18, 24, int(205 * (1 - i / EDGE_DEPTH) ** 2))
            at = i if side < 2 else EDGE_DEPTH - 1 - i
            strip.fill(color, (at, 0, 1, HEIGHT) if upright else (0, at, WIDTH, 1))
        return strip
    return shared_sprite(("edge", side), create)


def _get_puff(size):
    """Cụm khói mềm, làm tròn cỡ tới PUFF_STEP pixel để dùng lại."""
    size = max(PUFF_STEP, round(size / PUFF_STEP) * PUFF_STEP)

    def create():
        return pygame.transform.smoothscale(shared_sprite("puff", _build_puff), (size, size))
    return shared_sprite(("puff", size), create)


def _build_puff():
    small = pygame.Surface((32, 32), pygame.SRCALPHA)
    for i in range(32):
        for j in range(32):
            distance = math.hypot(i - 15.5, j - 15.5) / 16
            small.set_at((i, j), (104, 99, 94, int(215 * max(0.0, 1 - distance) ** 0.9)))
    return small


def _build_scorch():
    """Vết cháy xém: quầng đen mềm có các tia tỏa ra."""
    rng = random.Random(5)
    big = pygame.Surface((160, 160), pygame.SRCALPHA)
    big.fill((22, 16, 10, 0))
    for _ in range(26):
        angle, length = rng.uniform(0, 2 * math.pi), rng.uniform(34, 74)
        side = angle + math.pi / 2
        width = rng.uniform(5, 12)
        pygame.draw.polygon(big, (22, 16, 10, 150), [
            (80 + math.cos(side) * width, 80 + math.sin(side) * width),
            (80 - math.cos(side) * width, 80 - math.sin(side) * width),
            (80 + math.cos(angle) * length, 80 + math.sin(angle) * length)])
    pygame.draw.circle(big, (18, 13, 8, 190), (80, 80), 34)
    soft = pygame.transform.smoothscale(pygame.transform.smoothscale(big, (32, 32)), (130, 130))
    return Sprite(soft)


def _build_muzzle_flash():
    """Lưỡi lửa hướng sang phải, trục đặt ở gốc lửa (đầu nòng)."""
    big = pygame.Surface((192, 128), pygame.SRCALPHA)
    big.fill((255, 150, 40, 0))
    for color, scale in (((255, 140, 30, 200), 1.0), ((255, 205, 90, 235), 0.72), ((255, 250, 220, 255), 0.42)):
        for angle, length in ((0, 170), (0.55, 92), (-0.55, 92), (1.15, 52), (-1.15, 52)):
            length, width = length * scale, 20 * scale
            pygame.draw.polygon(big, color, [
                (16, 64 - width / 2), (16 + math.cos(angle) * length * 0.45 - math.sin(angle) * width, 64 + math.sin(angle) * length * 0.45 + math.cos(angle) * width),
                (16 + math.cos(angle) * length, 64 + math.sin(angle) * length),
                (16 + math.cos(angle) * length * 0.45 + math.sin(angle) * width, 64 + math.sin(angle) * length * 0.45 - math.cos(angle) * width),
                (16, 64 + width / 2)])
    return Sprite(pygame.transform.smoothscale(big, (54, 36)), pivot=(4, 18))
