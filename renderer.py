"""Vẽ thế giới trong trận: nền, bóng đổ, các vật thể theo đúng thứ tự lớp.

Chỉ đọc trạng thái của Game, không thay đổi gì ảnh hưởng tới lối chơi. Mọi thứ ngẫu nhiên
ở đây dùng seed riêng nên không làm lệch chuỗi ngẫu nhiên của ván đấu.
"""
import math
import random
import pygame
from settings import *
from assets import load_image, make_shadow, shared_sprite

GROUND_SEED = 2024


class Renderer:
    def __init__(self, screen):
        self.screen = screen
        self.shadow_walls = None    # Danh sách tường đã dựng bóng
        self.wall_shadows = []

    def prepare(self, walls):
        """Dựng sẵn các ảnh lớn trước khi vào trận để không bị khựng ở khung hình đầu tiên."""
        shared_sprite("ground", build_ground)
        shared_sprite("vignette", build_vignette)
        if self.shadow_walls is not walls:
            self.shadow_walls = walls
            self.wall_shadows = build_wall_shadows(walls)

    def draw(self, game):
        self.prepare(game.walls)
        screen = self.screen
        # Làm tròn camera một lần để mọi vật trượt cùng nhau, không rung lệch từng pixel
        camera_x, camera_y = (round(value) for value in game.get_camera())
        view = pygame.Rect(camera_x, camera_y, WIDTH, HEIGHT)
        visible_enemies = [enemy for enemy in game.enemies if not enemy.is_concealed()]
        tanks = visible_enemies + ([game.player] if game.player.hp > 0 else [])

        # 1. Nền và vệt bánh
        screen.blit(shared_sprite("ground", build_ground), (0, 0), view)
        for track in game.tracks:
            track.draw(screen, camera_x, camera_y)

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
            item.draw(screen, camera_x, camera_y)
        for tank in tanks:
            tank.draw(screen, camera_x, camera_y)
        for bush in game.bushes:
            bush.update_alpha(tanks)
            bush.draw(screen, camera_x, camera_y)
        for enemy in game.enemies: # Tia ngắm vẫn hiện khi địch nấp, để người chơi kịp né
            enemy.draw_warning(screen, camera_x, camera_y, game.walls)
        for bullet in game.player_bullets + game.enemy_bullets:
            bullet.draw(screen, camera_x, camera_y)
        for explosion in game.explosions:
            explosion.draw(screen, camera_x, camera_y)

        # 4. Không khí chung và thanh máu
        screen.blit(shared_sprite("vignette", build_vignette), (0, 0))
        for tank in tanks:
            tank.draw_bars(screen, camera_x, camera_y)


# ----------------------------------------------------------------------
# Dựng sẵn một lần
# ----------------------------------------------------------------------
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
