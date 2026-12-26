"""Vẽ thế giới trong trận: nền, bóng đổ, các vật thể theo đúng thứ tự lớp.

Chỉ đọc trạng thái của Game, không thay đổi gì ảnh hưởng tới lối chơi. Mọi thứ ngẫu nhiên
ở đây dùng seed riêng nên không làm lệch chuỗi ngẫu nhiên của ván đấu.
"""
import math
import random
import pygame
import fx as effects
import item as items
import gadgets
import hud
from settings import *
from assets import Sprite, load_image, load_tinted, make_glow, make_shadow, shared_sprite
from base_tank import visible_tanks
from enemy import build_warning_layer
from maps import DEFAULT_MAP, MAPS

GROUND_SEED = 2024
ITEM_GLOW = {"HP": (40, 170, 60), "MP": (30, 110, 210), "STAR": (200, 150, 30)}
# Độ sáng của quầng lửa theo từng khung ảnh nổ
EXPLOSION_GLOW = (0.7, 1.0, 0.95, 0.8, 0.6, 0.4, 0.22, 0.1)


class Renderer:
    def __init__(self, screen):
        self.screen = screen
        self.shadow_walls = None    # Danh sách tường đã dựng bóng
        self.wall_shadows = []

    def prepare(self, game_map, walls):
        """Dựng sẵn các ảnh lớn trước khi vào trận để không bị khựng ở khung hình đầu tiên."""
        get_world(game_map)
        shared_sprite("vignette", build_vignette)
        shared_sprite("shield", build_shield)
        shared_sprite("aura", build_aura)
        shared_sprite("armor", build_armor)
        shared_sprite("player ring", build_player_ring)
        for frame in range(len(EXPLOSION_GLOW)):
            for size in (EXPLOSION_SIZE, BIG_EXPLOSION_SIZE):
                make_glow(size, explosion_glow_color(frame))
        shared_sprite("boss warning", build_warning_layer)
        effects.prepare()
        hud.prepare()
        items.prepare()
        gadgets.prepare()
        if self.shadow_walls is not walls:
            self.shadow_walls = walls
            self.wall_shadows = build_wall_shadows(walls)

    def draw(self, game):
        if self.shadow_walls is not game.walls:
            self.prepare(game.map, game.walls)
        screen = self.screen
        # Làm tròn camera một lần để mọi vật trượt cùng nhau, không rung lệch từng pixel
        # Rung chỉ dời hình, không đụng tới game.get_camera() mà chuột dùng để ngắm
        fx = game.fx
        shake_x, shake_y = fx.get_shake()
        camera_x, camera_y = game.get_camera()
        camera_x, camera_y = round(camera_x + shake_x), round(camera_y + shake_y)
        view = pygame.Rect(camera_x, camera_y, WIDTH, HEIGHT)
        visible_enemies = visible_tanks(game.enemies)
        player = game.player
        wreck = game.get_visible_wreck()
        tanks = ([wreck] if wreck else []) + visible_enemies + ([player] if player.hp > 0 else [])
        for tank in tanks:
            tank.recoil = fx.get_recoil(tank)
            tank.hit_flash = fx.get_hit_flash(tank)
            tank.appear = fx.get_appear(tank)

        # 1. Nền và vệt bánh
        screen.blit(get_world(game.map), (0, 0), view.move(BORDER_SIZE, BORDER_SIZE))
        for track in game.tracks: # Địch ở khắp map nên phần lớn vệt bánh nằm ngoài màn hình
            if track.rect.colliderect(view):
                track.draw(screen, camera_x, camera_y)
        fx.draw_scorches(screen, camera_x, camera_y)
        for enemy in game.enemies:
            enemy.draw_ground_warning(screen, camera_x, camera_y)

        for gadget in game.gadgets:
            gadget.draw(screen, camera_x, camera_y)

        # 2. Bóng đổ xuống đất
        for image, rect in self.wall_shadows:
            if rect.colliderect(view):
                screen.blit(image, rect.move(-camera_x, -camera_y))
        for bush in game.bushes:
            bush.draw_shadow(screen, camera_x, camera_y)
        # Ảnh xoay chéo, nòng súng, bóng và thanh máu đều nằm gọn trong vùng nới thêm một thân xe mỗi phía
        near = [tank for tank in tanks if tank.get_rect().inflate(2 * tank.size, 2 * tank.size).colliderect(view)]
        for tank in near:
            tank.draw_shadow(screen, camera_x, camera_y)

        # 3. Vật thể từ thấp lên cao
        for wall in game.walls:
            if wall.rect.colliderect(view):
                wall.draw(screen, camera_x, camera_y)
        for item in game.items:
            if not item.is_dimmed():
                self.add_glow(item.x - camera_x, item.y - camera_y + item.get_bob(), 38, ITEM_GLOW[item.item_type])
            item.draw(screen, camera_x, camera_y)
        if player.hp > 0:
            ring = shared_sprite("player ring", build_player_ring)
            _blit_center(screen, ring, (round(player.x - camera_x), round(player.y - camera_y)))
        fx.draw_ghosts(screen, camera_x, camera_y)
        if player.hp > 0 and player.is_invincible:
            self.draw_invincible_aura(player.x - camera_x, player.y - camera_y, fx.time)
        for tank in near:
            tank.draw(screen, camera_x, camera_y)
        for bush in game.bushes:
            bush.update_alpha(tanks)
            bush.draw(screen, camera_x, camera_y)
        if player.hp > 0 and player.is_shielded:
            self.draw_shield(player.x - camera_x, player.y - camera_y, fx.time)
        if player.hp > 0 and player.is_active("armor"):
            self.draw_armor(player, camera_x, camera_y, fx.time)
        if player.hp > 0 and player.get_charge() is not None:
            self.draw_charge(player, game.walls, camera_x, camera_y, fx.time)
        for enemy in game.enemies: # Tia ngắm vẫn hiện khi địch nấp, để người chơi kịp né
            enemy.draw_warning(screen, camera_x, camera_y, game.walls)
        if game.map.bullet_shade:
            shade = shared_sprite(("bullet shade", game.map.bullet_shade), lambda: build_bullet_shade(game.map.bullet_shade))
            for bullet in game.player_bullets + game.enemy_bullets:
                _blit_center(screen, shade, (round(bullet.x - camera_x), round(bullet.y - camera_y)))
        for bullet in game.player_bullets + game.enemy_bullets:
            self.add_glow(bullet.x - camera_x, bullet.y - camera_y, *bullet.GLOW)
            bullet.draw(screen, camera_x, camera_y)
        fx.draw_flashes(screen, camera_x, camera_y)
        fx.draw_rings(screen, camera_x, camera_y)
        for explosion in game.explosions:
            self.add_glow(explosion.x - camera_x, explosion.y - camera_y, explosion.frames[0].get_width(),
                          explosion_glow_color(explosion.current_frame))
            explosion.draw(screen, camera_x, camera_y)
        fx.draw_particles(screen, camera_x, camera_y)

        # 4. Không khí chung và thanh máu
        screen.blit(shared_sprite("vignette", build_vignette), (0, 0))
        fx.draw_edges(screen, 0 < player.hp < player.max_hp * LOW_HP_RATIO)
        for tank in near:
            tank.draw_bars(screen, camera_x, camera_y)
        fx.draw_popups(screen, camera_x, camera_y)

    def add_glow(self, x, y, radius, color):
        self.screen.blit(make_glow(radius, color), (round(x - radius), round(y - radius)), special_flags=pygame.BLEND_RGB_ADD)

    def draw_shield(self, x, y, time):
        """Bong bóng xanh trong suốt, sáng tối nhịp nhàng."""
        bubble = shared_sprite("shield", build_shield)
        bubble.set_alpha(int(225 + 30 * math.sin(time / 130)))
        self.screen.blit(bubble, bubble.get_rect(center=(round(x), round(y))))

    def draw_armor(self, player, camera_x, camera_y, time):
        """Bốn tấm thép xoay chậm quanh xe, nhấp nháy khi sắp hết."""
        plates = shared_sprite("armor", build_armor)
        ending = player.get_active_ratio("armor") < 0.2 and int(time / 90) % 2
        plates.draw(self.screen, player.x - camera_x, player.y - camera_y, time * 0.06 % 360, 110 if ending else 235)

    def draw_charge(self, player, walls, camera_x, camera_y, time):
        """Quả cầu sáng lớn dần ở đầu nòng, đầy rồi thì rung."""
        power = player.get_charge()
        x, y = player.get_muzzle(walls)
        x, y = x - camera_x, y - camera_y
        radius = 4 + round(9 * power) + (round(1.5 * math.sin(time / 25)) if power == 1 else 0)
        self.add_glow(x, y, 18 + 4 * round(9 * power), (60, 190, 215))
        pygame.draw.circle(self.screen, (120, 230, 250), (x, y), radius)
        pygame.draw.circle(self.screen, WHITE, (x, y), radius * 0.6)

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


def get_world(game_map):
    return shared_sprite(("world", game_map.id), lambda: build_world(game_map))


def build_ground(game_map=MAPS[DEFAULT_MAP]):
    """Toàn bộ mặt đất của bản đồ: gạch nền, rồi rải mảng màu, đất, sỏi, hoa theo seed cố định."""
    ground = pygame.Surface((MAP_WIDTH, MAP_HEIGHT)).convert()
    tile = load_tinted(game_map.ground_image, game_map.ground_ramp, alpha=False)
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

    # Mảng màu đậm nhạt rất lớn phá đi cảm giác lát gạch lặp lại
    for _ in range(46):
        color = rng.choice(game_map.patches)
        _blit_center(ground, _soft_patch(rng, rng.randint(240, 460), color), anywhere())
    for _ in range(26):
        x, y = anywhere()
        size = rng.randint(90, 210)
        _blit_center(ground, _soft_patch(rng, size, game_map.dirt[0]), (x, y))
        _blit_center(ground, _soft_patch(rng, int(size * 0.6), game_map.dirt[1]), (x, y))
        for _ in range(size // 14): # Sỏi vụn nằm trong mảng đất
            _draw_pebble(ground, rng, x + rng.gauss(0, size / 5), y + rng.gauss(0, size / 5), game_map.pebble_edge)
    for _ in range(38):
        x, y = anywhere()
        for _ in range(rng.randint(1, 4)):
            _draw_pebble(ground, rng, x + rng.gauss(0, 14), y + rng.gauss(0, 14), game_map.pebble_edge)
    DECORS[game_map.decor](ground, rng, anywhere, game_map.decor_colors)
    return ground


def scatter_flowers(ground, rng, anywhere, colors):
    flowers = [_make_flower(petal) for petal in colors]
    for _ in range(60):
        x, y = anywhere()
        flower = rng.choice(flowers)
        for _ in range(rng.randint(2, 6)):
            _blit_center(ground, flower, (x + rng.gauss(0, 26), y + rng.gauss(0, 26)))


def ripple_dunes(ground, rng, anywhere, colors):
    """Từng cụm gợn cát song song: một nét sáng, một nét tối ngay bên dưới."""
    light, dark = colors
    for _ in range(70):
        x, y = anywhere()
        length, tilt = rng.randint(90, 230), rng.uniform(-0.25, 0.25)
        for i in range(rng.randint(3, 6)):
            start, reach = x + rng.randint(-24, 24), length * rng.uniform(0.6, 1)
            points = [(start + reach * t / 14, y + 19 * i + tilt * reach * t / 14 + 5 * math.sin(t / 2.2 + i)) for t in range(15)]
            pygame.draw.aalines(ground, dark, False, [(px, py + 2) for px, py in points])
            pygame.draw.aalines(ground, light, False, points)


def lay_paving(ground, rng, anywhere, colors):
    """Đường lát tấm bê tông cũ: khe giữa các tấm bị đứt quãng, vài vết nứt gãy khúc."""
    joint, light = colors
    side = 120
    for x in range(0, MAP_WIDTH, side):
        for y in range(0, MAP_HEIGHT, side):
            for end in ((x + side, y), (x, y + side)):
                if rng.random() < 0.72:
                    pygame.draw.line(ground, light, (x + 1, y + 1), (end[0] + 1, end[1] + 1))
                    pygame.draw.line(ground, joint, (x, y), end, 2)
    for _ in range(80):
        x, y = anywhere()
        angle = rng.uniform(0, 2 * math.pi)
        points = [(x, y)]
        for _ in range(rng.randint(3, 7)):
            angle += rng.uniform(-0.7, 0.7)
            x, y = x + math.cos(angle) * rng.randint(12, 30), y + math.sin(angle) * rng.randint(12, 30)
            points.append((x, y))
        pygame.draw.lines(ground, joint, False, points, 2)


# Tên trong maps.py -> hàm vẽ nhận (ảnh nền, bộ sinh số ngẫu nhiên, hàm chọn chỗ bất kỳ, các màu)
DECORS = {"flowers": scatter_flowers, "dunes": ripple_dunes, "paving": lay_paving}


def build_world(game_map):
    """Mặt đất cùng lớp viền bao quanh, bóng viền đổ vào trong map. Map bắt đầu ở (BORDER_SIZE, BORDER_SIZE)."""
    world = pygame.Surface((MAP_WIDTH + 2 * BORDER_SIZE, MAP_HEIGHT + 2 * BORDER_SIZE)).convert()
    world.fill(game_map.outside)
    inside = pygame.Rect(BORDER_SIZE, BORDER_SIZE, MAP_WIDTH, MAP_HEIGHT)
    world.blit(build_ground(game_map), inside)

    # Bóng loang vào trong. Ánh sáng từ trên trái nên cạnh trên và cạnh trái đổ bóng dài hơn
    for length, start, step in [(70, inside.topleft, (0, 1)), (70, inside.topleft, (1, 0)),
                                (34, inside.bottomleft, (0, -1)), (34, inside.topright, (-1, 0))]:
        size = (MAP_WIDTH, 1) if step[1] else (1, MAP_HEIGHT)
        for i in range(length):
            line = pygame.Surface(size)
            line.set_alpha(int(150 * (1 - i / length) ** 1.6))
            # Cạnh dưới và phải lùi 1 pixel vì tọa độ góc nằm ngoài map
            offset = i if sum(step) > 0 else i + 1
            world.blit(line, (start[0] + step[0] * offset, start[1] + step[1] * offset))

    BORDERS[game_map.border](world, random.Random(GROUND_SEED + 1), game_map)
    return world


def plant_trees(world, rng, game_map):
    """Viền là rừng cây rậm."""
    _line_edges(world, rng, _make_trees())


def pile_rocks(world, rng, game_map):
    """Viền là vách đá: các tảng lớn chồng lên nhau, càng ra xa càng tối."""
    _line_edges(world, rng, _make_rocks(game_map, (112, 126), (6, 84, 187, 264)))


def pile_rubble(world, rng, game_map):
    """Viền là đống đổ nát: mảnh tường vỡ nằm nghiêng ngả."""
    _line_edges(world, rng, _make_rocks(game_map, (74, 104), (14, 38, 63, 118, 205, 322)))


def _line_edges(world, rng, trees):
    """Xếp ba hàng vật dọc bốn cạnh. trees: 3 mức tối, mỗi mức vài cặp (ảnh, bóng)."""
    # Hàng ngoài cùng vẽ trước và tối hơn. Hàng trong chỉ nhô vào map vài pixel để không che xe
    for depth, shade in [(150, 2), (98, 1), (44, 0)]:
        spots = [(x, side) for x in range(-150, MAP_WIDTH + 150, 58) for side in (-depth, MAP_HEIGHT + depth)]
        spots += [(side, y) for y in range(-150, MAP_HEIGHT + 150, 58) for side in (-depth, MAP_WIDTH + depth)]
        rng.shuffle(spots)
        for x, y in spots:
            # Bỏ các cây của hàng này lọt vào trong map ở chỗ hai cạnh gặp nhau
            if -depth < x < MAP_WIDTH + depth and -depth < y < MAP_HEIGHT + depth:
                continue
            tree, shadow = rng.choice(trees[shade])
            along = (rng.randint(-10, 10), rng.randint(-5, 5))
            if abs(x) == depth or x == MAP_WIDTH + depth:
                along = along[::-1]
            center = (x + BORDER_SIZE + along[0], y + BORDER_SIZE + along[1])
            _blit_center(world, shadow, (center[0] + 8, center[1] + 10))
            _blit_center(world, tree, center)


# Tên viền trong maps.py -> hàm vẽ nhận (ảnh cả thế giới, bộ sinh số ngẫu nhiên có seed cố định, map)
BORDERS = {"trees": plant_trees, "rocks": pile_rocks, "rubble": pile_rubble}


def _make_trees():
    """Tán cây cắt từ ảnh bụi cỏ rồi làm tối. Trả về 3 mức tối, mỗi mức vài cặp (cây, bóng)."""
    crowns = []
    for name in ('bush1.png', 'bush2.png'):
        image = load_image(name)
        if image:
            crowns.append(image.subsurface(image.get_bounding_rect(min_alpha=40)))
    if not crowns:
        crown = pygame.Surface((100, 100), pygame.SRCALPHA)
        pygame.draw.circle(crown, (70, 130, 50), (50, 50), 50)
        crowns = [crown]
    levels = []
    for tint in ((122, 142, 104), (88, 106, 76), (60, 76, 54)):
        level = []
        for crown in crowns:
            for size, angle in ((92, 0), (98, 90), (90, 200), (96, 285)):
                tree = pygame.transform.rotozoom(pygame.transform.smoothscale(crown, (size, size)), angle, 1)
                tree.fill((*tint, 255), special_flags=pygame.BLEND_RGBA_MULT)
                level.append((tree, make_shadow(tree)[0]))
        levels.append(level)
    return levels


def _make_rocks(game_map, sizes, angles):
    """Tảng đá từ ảnh gạch tường tô lại màu, cùng dạng với _make_trees()."""
    tile = load_tinted(game_map.wall_image, game_map.border_ramp)
    if tile is None:
        tile = pygame.Surface((100, 100), pygame.SRCALPHA)
        tile.fill((110, 90, 80))
    levels = []
    for light in (235, 160, 104):
        level = []
        for size in sizes:
            for angle in angles:
                rock = pygame.transform.rotozoom(pygame.transform.smoothscale(tile, (size, size)), angle, 1)
                rock.fill((light, light, light, 255), special_flags=pygame.BLEND_RGBA_MULT)
                level.append((rock, make_shadow(rock)[0]))
        levels.append(level)
    return levels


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


def _draw_pebble(surface, rng, x, y, edge):
    width = rng.randint(4, 9)
    rect = pygame.Rect(int(x), int(y), width, max(3, int(width * 0.75)))
    shade = rng.randint(118, 160)
    pygame.draw.ellipse(surface, edge, rect.move(1, 2))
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


def build_bullet_shade(strength):
    """Quầng tối mềm dưới viên đạn, để đạn vàng và đạn đỏ nổi trên cát."""
    small = pygame.Surface((32, 32), pygame.SRCALPHA)
    for i in range(32):
        for j in range(32):
            distance = math.hypot(i - 15.5, j - 15.5) / 16
            small.set_at((i, j), (52, 26, 10, int(strength * max(0.0, 1 - distance) ** 0.8)))
    return pygame.transform.smoothscale(small, (64, 64))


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


def build_armor():
    """Bốn tấm thép cong quanh xe."""
    scale, radius = 3, SHIELD_RADIUS
    size = (2 * radius + 8) * scale
    big = pygame.Surface((size, size), pygame.SRCALPHA)

    def arc(middle, spread, inner, outer):
        steps = [middle - spread + 2 * spread * i / 12 for i in range(13)]
        return [(size / 2 + math.cos(a) * r * scale, size / 2 + math.sin(a) * r * scale)
                for angles, r in ((steps, outer), (steps[::-1], inner)) for a in angles]

    for i in range(4):
        middle = math.pi * i / 2
        pygame.draw.polygon(big, (34, 40, 48, 235), arc(middle, 0.56, radius - 9, radius + 2))
        pygame.draw.polygon(big, (150, 166, 180, 235), arc(middle, 0.53, radius - 7, radius))
        pygame.draw.polygon(big, (232, 240, 246, 235), arc(middle, 0.53, radius - 3, radius))
    return Sprite(pygame.transform.smoothscale(big, (size // scale, size // scale)))


def build_player_ring():
    """Vòng sáng mảnh dưới xe người chơi: viền tối mỏng hai bên để nổi trên mọi nền."""
    radius, scale = PLAYER_RING_RADIUS, 4
    size = 2 * radius + 10
    big = pygame.Surface((size * scale, size * scale), pygame.SRCALPHA)
    center = (size * scale // 2,) * 2
    pygame.draw.circle(big, (190, 240, 255, 26), center, radius * scale)
    pygame.draw.circle(big, (10, 40, 50, 80), center, (radius + 2) * scale, 5 * scale)
    pygame.draw.circle(big, (205, 246, 255, 215), center, (radius + 1) * scale, 2 * scale + 2)
    return pygame.transform.smoothscale(big, (size, size))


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
    image = pygame.transform.smoothscale(small, (WIDTH, HEIGHT))
    image.set_alpha(255, pygame.RLEACCEL) # Gần nửa ảnh trong suốt: nén lại để dán nhanh hơn
    return image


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
