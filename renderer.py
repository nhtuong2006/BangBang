"""Vẽ thế giới trong trận: nền, bóng đổ, các vật thể theo đúng thứ tự lớp.

Chỉ đọc trạng thái của Game, không thay đổi gì ảnh hưởng tới lối chơi. Mọi thứ ngẫu nhiên
ở đây dùng seed riêng nên không làm lệch chuỗi ngẫu nhiên của ván đấu.
"""
import math
import random
import pygame
import fx as effects
import item as items
import ui
from settings import *
from assets import load_image, make_glow, make_shadow, shared_sprite

GROUND_SEED = 2024
ITEM_GLOW = {"HP": (40, 170, 60), "MP": (30, 110, 210), "STAR": (200, 150, 30)}
# Độ sáng của quầng lửa theo từng khung ảnh nổ
EXPLOSION_GLOW = (0.7, 1.0, 0.95, 0.8, 0.6, 0.4, 0.22, 0.1)


class Renderer:
    def __init__(self, screen):
        self.screen = screen
        self.shadow_walls = None    # Danh sách tường đã dựng bóng
        self.wall_shadows = []

    def prepare(self, walls):
        """Dựng sẵn các ảnh lớn trước khi vào trận để không bị khựng ở khung hình đầu tiên."""
        shared_sprite("ground", build_ground)
        shared_sprite("vignette", build_vignette)
        shared_sprite("shield", build_shield)
        shared_sprite("aura", build_aura)
        for frame in range(len(EXPLOSION_GLOW)):
            make_glow(EXPLOSION_SIZE, explosion_glow_color(frame))
        effects.prepare()
        ui.prepare()
        items.prepare()
        if self.shadow_walls is not walls:
            self.shadow_walls = walls
            self.wall_shadows = build_wall_shadows(walls)

    def draw(self, game):
        if self.shadow_walls is not game.walls:
            self.prepare(game.walls)
        screen = self.screen
        # Làm tròn camera một lần để mọi vật trượt cùng nhau, không rung lệch từng pixel
        # Rung chỉ dời hình, không đụng tới game.get_camera() mà chuột dùng để ngắm
        fx = game.fx
        shake_x, shake_y = fx.get_shake()
        camera_x, camera_y = game.get_camera()
        camera_x = round(max(0, min(camera_x + shake_x, MAP_WIDTH - WIDTH)))
        camera_y = round(max(0, min(camera_y + shake_y, MAP_HEIGHT - HEIGHT)))
        view = pygame.Rect(camera_x, camera_y, WIDTH, HEIGHT)
        visible_enemies = [enemy for enemy in game.enemies if not enemy.is_concealed()]
        player = game.player
        tanks = visible_enemies + ([player] if player.hp > 0 else [])
        for tank in tanks:
            tank.recoil = fx.get_recoil(tank)
            tank.hit_flash = fx.get_hit_flash(tank)

        # 1. Nền và vệt bánh
        screen.blit(shared_sprite("ground", build_ground), (0, 0), view)
        for track in game.tracks:
            track.draw(screen, camera_x, camera_y)
        fx.draw_scorches(screen, camera_x, camera_y)

        # 2. Bóng đổ xuống đất
        for image, rect in self.wall_shadows:
            if rect.colliderect(view):
                screen.blit(image, rect.move(-camera_x, -camera_y))
        for bush in game.bushes:
            bush.draw_shadow(screen, camera_x, camera_y)
        for tank in tanks:
            tank.draw_shadow(screen, camera_x, camera_y)

        # 3. Vật thể từ thấp lên cao
        for wall in game.walls:
            if wall.rect.colliderect(view):
                wall.draw(screen, camera_x, camera_y)
        for item in game.items:
            if not item.is_dimmed():
                self.add_glow(item.x - camera_x, item.y - camera_y + item.get_bob(), 38, ITEM_GLOW[item.item_type])
            item.draw(screen, camera_x, camera_y)
        fx.draw_ghosts(screen, camera_x, camera_y)
        if player.hp > 0 and player.is_invincible:
            self.draw_invincible_aura(player.x - camera_x, player.y - camera_y, fx.time)
        for tank in tanks:
            tank.draw(screen, camera_x, camera_y)
        for bush in game.bushes:
            bush.update_alpha(tanks)
            bush.draw(screen, camera_x, camera_y)
        if player.hp > 0 and player.is_shielded:
            self.draw_shield(player.x - camera_x, player.y - camera_y, fx.time)
        for enemy in game.enemies: # Tia ngắm vẫn hiện khi địch nấp, để người chơi kịp né
            enemy.draw_warning(screen, camera_x, camera_y, game.walls)
        for bullet in game.player_bullets + game.enemy_bullets:
            self.add_glow(bullet.x - camera_x, bullet.y - camera_y, *bullet.GLOW)
            bullet.draw(screen, camera_x, camera_y)
        fx.draw_flashes(screen, camera_x, camera_y)
        for explosion in game.explosions:
            self.add_glow(explosion.x - camera_x, explosion.y - camera_y, EXPLOSION_SIZE,
                          explosion_glow_color(explosion.current_frame))
            explosion.draw(screen, camera_x, camera_y)
        fx.draw_particles(screen, camera_x, camera_y)

        # 4. Không khí chung và thanh máu
        screen.blit(shared_sprite("vignette", build_vignette), (0, 0))
        for tank in tanks:
            tank.draw_bars(screen, camera_x, camera_y)

    def add_glow(self, x, y, radius, color):
        self.screen.blit(make_glow(radius, color), (round(x - radius), round(y - radius)), special_flags=pygame.BLEND_RGB_ADD)

    def draw_shield(self, x, y, time):
        """Bong bóng xanh trong suốt, sáng tối nhịp nhàng."""
        bubble = shared_sprite("shield", build_shield)
        bubble.set_alpha(int(225 + 30 * math.sin(time / 130)))
        self.screen.blit(bubble, bubble.get_rect(center=(round(x), round(y))))

    def draw_invincible_aura(self, x, y, time):
        """Quầng vàng nhấp nháy quanh xe."""
        pulse = 0.5 + 0.5 * math.sin(time / 90)
        aura = shared_sprite("aura", build_aura)
        aura.set_alpha(int(120 + 135 * pulse))
        self.screen.blit(aura, aura.get_rect(center=(round(x), round(y))))


# ----------------------------------------------------------------------
# Dựng sẵn một lần
# ----------------------------------------------------------------------
def explosion_glow_color(frame):
    strength = EXPLOSION_GLOW[min(frame, len(EXPLOSION_GLOW) - 1)]
    return (int(255 * strength), int(140 * strength), int(35 * strength))


def build_ground():
    """Toàn bộ mặt đất của bản đồ: gạch cỏ, rồi rải mảng màu, đất, sỏi, hoa theo seed cố định."""
    ground = pygame.Surface((MAP_WIDTH, MAP_HEIGHT)).convert()
    tile = load_image('ground_tile.png', alpha=False)
    if tile:
        for x in range(0, MAP_WIDTH, tile.get_width()):
            for y in range(0, MAP_HEIGHT, tile.get_height()):
                ground.blit(tile, (x, y))
    else:
        # Nền kẻ ô dự phòng khi thiếu ảnh
        ground.fill((210, 230, 240))
        for x in range(0, MAP_WIDTH, 60):
            pygame.draw.line(ground, (180, 200, 210), (x, 0), (x, MAP_HEIGHT), 2)
        for y in range(0, MAP_HEIGHT, 60):
            pygame.draw.line(ground, (180, 200, 210), (0, y), (MAP_WIDTH, y), 2)

    rng = random.Random(GROUND_SEED)

    def anywhere():
        return rng.randrange(MAP_WIDTH), rng.randrange(MAP_HEIGHT)

    # Mảng cỏ đậm nhạt rất lớn phá đi cảm giác lát gạch lặp lại
    for _ in range(46):
        color = rng.choice([(28, 62, 14, 60), (150, 170, 60, 36), (44, 84, 20, 54)])
        _blit_center(ground, _soft_patch(rng, rng.randint(240, 460), color), anywhere())
    for _ in range(26):
        x, y = anywhere()
        size = rng.randint(90, 210)
        _blit_center(ground, _soft_patch(rng, size, (112, 84, 46, 150)), (x, y))
        _blit_center(ground, _soft_patch(rng, int(size * 0.6), (134, 104, 62, 130)), (x, y))
        for _ in range(size // 14): # Sỏi vụn nằm trong mảng đất
            _draw_pebble(ground, rng, x + rng.gauss(0, size / 5), y + rng.gauss(0, size / 5))
    for _ in range(38):
        x, y = anywhere()
        for _ in range(rng.randint(1, 4)):
            _draw_pebble(ground, rng, x + rng.gauss(0, 14), y + rng.gauss(0, 14))
    flowers = [_make_flower(petal) for petal in ((240, 240, 232), (244, 214, 92), (206, 160, 222))]
    for _ in range(60):
        x, y = anywhere()
        flower = rng.choice(flowers)
        for _ in range(rng.randint(2, 6)):
            _blit_center(ground, flower, (x + rng.gauss(0, 26), y + rng.gauss(0, 26)))
    return ground


def _blit_center(surface, image, center):
    surface.blit(image, image.get_rect(center=center))


def _soft_patch(rng, size, color):
    """Mảng màu loang, méo mó tự nhiên: vẽ vài hình tròn ở cỡ nhỏ rồi phóng to cho mềm viền."""
    small = 24
    mask = pygame.Surface((small, small), pygame.SRCALPHA)
    mask.fill((*color[:3], 0))
    for _ in range(7):
        angle, distance = rng.uniform(0, 2 * math.pi), rng.uniform(0, 5)
        center = (small / 2 + math.cos(angle) * distance, small / 2 + math.sin(angle) * distance)
        pygame.draw.circle(mask, color, center, rng.uniform(2.5, 5))
    # Thu nhỏ rồi phóng to hai lần để viền loang dần
    soft = pygame.transform.smoothscale(pygame.transform.smoothscale(mask, (12, 12)), (48, 48))
    return pygame.transform.smoothscale(soft, (size, int(size * rng.uniform(0.7, 1))))


def _draw_pebble(surface, rng, x, y):
    width = rng.randint(4, 9)
    rect = pygame.Rect(int(x), int(y), width, max(3, int(width * 0.75)))
    shade = rng.randint(118, 160)
    pygame.draw.ellipse(surface, (48, 62, 24), rect.move(1, 2))
    pygame.draw.ellipse(surface, (shade, shade - 6, shade - 18), rect)
    pygame.draw.ellipse(surface, (shade + 34, shade + 30, shade + 18), (rect.x + 1, rect.y + 1, width // 2, max(2, rect.h // 2)))


def _make_flower(petal):
    """Bông hoa 5 cánh, vẽ to gấp 6 lần rồi thu nhỏ cho mịn."""
    big = pygame.Surface((66, 66), pygame.SRCALPHA)
    pygame.draw.circle(big, (30, 58, 14, 130), (37, 40), 22)
    for i in range(5):
        angle = math.radians(72 * i - 90)
        center = (33 + math.cos(angle) * 14, 33 + math.sin(angle) * 14)
        pygame.draw.circle(big, petal, center, 11)
    pygame.draw.circle(big, (232, 160, 44), (33, 33), 8)
    return pygame.transform.smoothscale(big, (11, 11))


def build_shield():
    """Vẽ to gấp 3 rồi thu nhỏ: gần trong suốt ở giữa, đậm dần ra viền, có vệt sáng phía trên trái."""
    radius = SHIELD_RADIUS * 3
    size = 2 * radius + 12
    big = pygame.Surface((size, size), pygame.SRCALPHA)
    center = (size // 2, size // 2)
    for r in range(radius, 0, -3):
        edge = r / radius
        pygame.draw.circle(big, (90, 190, 255, int(26 + 105 * edge ** 5)), center, r)
    pygame.draw.circle(big, (205, 242, 255, 235), center, radius, 7)
    inner = pygame.Rect(0, 0, int(radius * 1.62), int(radius * 1.62))
    inner.center = center
    pygame.draw.arc(big, (255, 255, 255, 190), inner, math.radians(108), math.radians(162), 10)
    return pygame.transform.smoothscale(big, (size // 3, size // 3))


def build_aura():
    size = 64
    small = pygame.Surface((size, size), pygame.SRCALPHA)
    for i in range(size):
        for j in range(size):
            distance = math.hypot(i - size / 2 + 0.5, j - size / 2 + 0.5) / (size / 2)
            ring = max(0.0, 1 - abs(distance - 0.62) / 0.38)
            small.set_at((i, j), (255, 214, 70, int(215 * ring ** 1.4)))
    return pygame.transform.smoothscale(small, (170, 170))


def build_vignette():
    """Tối nhẹ dần về bốn góc màn hình."""
    columns, rows = WIDTH // 16, HEIGHT // 16
    small = pygame.Surface((columns, rows), pygame.SRCALPHA)
    for c in range(columns):
        for r in range(rows):
            dx, dy = (c + 0.5) / columns * 2 - 1, (r + 0.5) / rows * 2 - 1
            distance = math.hypot(dx, dy) / math.sqrt(2)
            strength = max(0.0, (distance - 0.5) / 0.5)
            small.set_at((c, r), (8, 14, 4, int(VIGNETTE_ALPHA * strength ** 1.5)))
    return pygame.transform.smoothscale(small, (WIDTH, HEIGHT))


def build_wall_shadows(walls):
    """Bóng của từng cụm tường. Tường dính nhau dùng chung một bóng để chỗ giao không bị đậm gấp đôi."""
    clusters = []
    for wall in walls:
        group = [wall]
        reach = wall.rect.inflate(2, 2)
        for cluster in [c for c in clusters if any(reach.colliderect(w.rect) for w in c)]:
            clusters.remove(cluster)
            group += cluster
        clusters.append(group)

    shadows = []
    reach_x, reach_y = WALL_SHADOW_OFFSET
    for cluster in clusters:
        area = cluster[0].rect.unionall([wall.rect for wall in cluster])
        shape = pygame.Surface((area.width + reach_x, area.height + reach_y), pygame.SRCALPHA)
        steps = max(reach_x, reach_y)
        for i in range(steps + 1): # Kéo dài liền mạch từ chân tường ra
            for wall in cluster:
                position = (wall.rect.x - area.x + reach_x * i // steps, wall.rect.y - area.y + reach_y * i // steps)
                if wall.image:
                    shape.blit(wall.image, position)
                else:
                    shape.fill(BLACK, (position, wall.rect.size))
        image, margin = make_shadow(shape)
        shadows.append((image, image.get_rect(topleft=(area.x - margin, area.y - margin))))
    return shadows
