"""Phần chung của mọi chiếc tank: di chuyển, va chạm, vệt bánh xe, ngắm bắn và vẽ thân xe."""
import math
import pygame
from settings import *
from game_clock import game_clock
from bullet import muzzle_position
from command import Command
from assets import Sprite, load_image, shared_sprite
from effects import TrackMark, rotate_body, turn_towards
from ui import draw_bar


def visible_tanks(tanks):
    """Các xe không nấp trong bụi. Mọi thứ hiện lên màn hình về địch đều phải đi qua đây."""
    return [tank for tank in tanks if not tank.is_concealed()]


class BaseTank:
    # Lớp con chỉ cần đổi các giá trị này để có một loại tank mới
    SIZE = ENEMY_SIZE
    SPEED = ENEMY_SPEED
    MAX_HP = ENEMY_MAX_HP
    BODY_IMAGE = None
    TURRET_IMAGE = None
    TURRET_ZOOM = ENEMY_TURRET_ZOOM # Cạnh ảnh tháp pháo so với SIZE
    TURRET_MOUNT = ENEMY_BODY_MOUNT # Lỗ đặt tháp pháo lùi sau tâm xe bao nhiêu so với SIZE
    FALLBACK_COLOR = BLUE           # Màu thân xe khi thiếu ảnh
    TINT = None                     # Màu phủ lên ảnh thân và tháp pháo

    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.size = self.SIZE
        self.speed = self.SPEED
        self.max_hp = self.MAX_HP
        self.hp = self.max_hp
        self.angle_rad = 0              # Góc nòng súng
        self.body_angle = -90           # Hướng thân xe theo độ, ban đầu hướng lên
        self.is_hidden = False
        self.reveal_timer = 0
        self.last_command = Command()
        self.slow = 1                   # Hệ số tốc độ khi đang dính bẫy, Game đặt lại mỗi khung hình
        self.knock = (0, 0)             # Quãng đường còn bị đẩy lùi
        self.recoil = 0                 # Các giá trị chỉ để vẽ, Renderer đặt trước mỗi khung hình
        self.hit_flash = 0
        self.appear = 1                 # Đã hiện rõ bao nhiêu, từ 0 tới 1

        self.last_track_pos = (self.x, self.y)
        self.track_distance = 20        # Cứ đi được 20 pixel thì in 1 vệt bánh xe
        self.track_image = load_image('track.png', (self.size, self.size))
        self.body_sprite = self.load_body()
        self.turret_sprite = self.load_turret()

    # --- Trạng thái ---
    def get_rect(self):
        half_size = self.size // 2
        return pygame.Rect(self.x - half_size, self.y - half_size, self.size, self.size)

    def is_concealed(self):
        """Đang ở trong bụi cỏ và không bị lộ do vừa bắn."""
        return self.is_hidden and game_clock.get_ticks() > self.reveal_timer

    # --- Thực hiện lệnh ---
    def update(self, command, walls, tracks_list):
        """Thực hiện lệnh của một khung hình, trả về danh sách đạn vừa bắn."""
        self.last_command = command
        if command.aim is not None:
            self.angle_rad = command.aim
        self.move(command, walls, tracks_list)
        return self.fire(command, walls)

    def fire(self, command, walls):
        return []

    def move(self, command, walls, tracks_list):
        dx, dy = command.move_x, command.move_y
        # Chuẩn hóa để đi chéo không nhanh hơn đi thẳng
        length = math.hypot(dx, dy)
        if length > 1:
            dx, dy = dx / length, dy / length
        if dx == 0 and dy == 0:
            return

        self.push(dx * self.speed * self.slow, dy * self.speed * self.slow, walls)

        move_angle_deg = math.degrees(math.atan2(dy, dx))
        self.body_angle = turn_towards(self.body_angle, move_angle_deg, BODY_TURN_SPEED)
        self.leave_track(move_angle_deg, tracks_list)

    def knock_back(self, angle, distance):
        self.knock = (math.cos(angle) * distance, math.sin(angle) * distance)

    def slide(self, walls):
        """Trượt đi phần lực đẩy lùi còn lại, nhanh lúc đầu rồi chậm dần."""
        dx, dy = self.knock
        if (dx, dy) == (0, 0):
            return
        self.push(dx * 0.2, dy * 0.2, walls)
        self.knock = (dx * 0.8, dy * 0.8) if math.hypot(dx, dy) > 3 else (0, 0)

    def push(self, dx, dy, walls):
        """Dời xe đi (dx, dy), không đi xuyên tường hay ra khỏi map. Từng trục một để trượt dọc tường."""
        half_size = self.size // 2
        old_x, old_y = self.x, self.y

        self.x = max(half_size, min(self.x + dx, MAP_WIDTH - half_size))
        if self.hits_wall(walls):
            self.x = old_x
        self.y = max(half_size, min(self.y + dy, MAP_HEIGHT - half_size))
        if self.hits_wall(walls):
            self.y = old_y

    def hits_wall(self, walls):
        rect = self.get_rect()
        return any(rect.colliderect(wall.rect) for wall in walls)

    def leave_track(self, move_angle_deg, tracks_list):
        distance = math.hypot(self.x - self.last_track_pos[0], self.y - self.last_track_pos[1])
        if distance >= self.track_distance and self.track_image:
            tracks_list.append(TrackMark(self.x, self.y, move_angle_deg, self.track_image))
            self.last_track_pos = (self.x, self.y)

    def get_turret_pivot(self):
        """Trục xoay của tháp pháo, nằm đúng lỗ tròn trên thân xe. Góc ngắm và đạn tính từ đây."""
        heading = math.radians(self.body_angle)
        back = self.size * self.TURRET_MOUNT
        return (self.x - math.cos(heading) * back, self.y - math.sin(heading) * back)

    def get_aim_origin(self):
        """Điểm mà AI ngắm và đường đạn bắt đầu từ đó."""
        return self.get_turret_pivot()

    def get_muzzle(self, walls, max_length=None):
        length = TURRET_BARREL * self.size * self.TURRET_ZOOM / SPRITE_SIZE
        if max_length is not None:
            length = min(length, max_length)
        return muzzle_position(*self.get_turret_pivot(), self.angle_rad, length, walls)

    # --- Hình ảnh ---
    def make_fallback_body(self):
        image = pygame.Surface((self.size, self.size), pygame.SRCALPHA)
        image.fill(self.FALLBACK_COLOR)
        return image

    def load_body(self):
        def create():
            image = load_image(self.BODY_IMAGE, (self.size, self.size)) or self.make_fallback_body()
            return Sprite(self.apply_tint(image), rotate=rotate_body)
        return shared_sprite((self.BODY_IMAGE, self.size, self.TINT), create)

    def apply_tint(self, image):
        if self.TINT is None:
            return image
        image = image.copy() # Ảnh gốc dùng chung với xe khác
        image.fill(self.TINT, special_flags=pygame.BLEND_RGB_MULT)
        return image

    def load_turret(self):
        side = round(self.size * self.TURRET_ZOOM)
        pivot = (TURRET_PIVOT[0] * side / SPRITE_SIZE, TURRET_PIVOT[1] * side / SPRITE_SIZE)

        def create():
            image = load_image(self.TURRET_IMAGE, (side, side))
            if image is None:
                image = pygame.Surface((side, side), pygame.SRCALPHA)
                pygame.draw.circle(image, RED, pivot, side // 6)
                pygame.draw.rect(image, RED, (pivot[0], pivot[1] - 5, side - pivot[0], 10))
            return Sprite(self.apply_tint(image), pivot)
        return shared_sprite((self.TURRET_IMAGE, side, self.TINT), create)

    def draw_body(self, surface, draw_x, draw_y, alpha=255):
        self.body_sprite.draw(surface, draw_x, draw_y, self.body_angle, alpha)
        if self.hit_flash:
            self.body_sprite.draw_tinted(surface, draw_x, draw_y, self.body_angle, WHITE, self.hit_flash)

    def draw_turret(self, surface, draw_x, draw_y, alpha=255):
        pivot_x, pivot_y = self.get_turret_pivot()
        x = draw_x + pivot_x - self.x - math.cos(self.angle_rad) * self.recoil
        y = draw_y + pivot_y - self.y - math.sin(self.angle_rad) * self.recoil
        angle_deg = math.degrees(self.angle_rad)
        shadow_x, shadow_y = TURRET_SHADOW_OFFSET
        self.turret_sprite.draw_shadow(surface, x + shadow_x, y + shadow_y, angle_deg, alpha)
        self.turret_sprite.draw(surface, x, y, angle_deg, alpha)
        if self.hit_flash:
            self.turret_sprite.draw_tinted(surface, x, y, angle_deg, WHITE, self.hit_flash)

    def draw_shadow(self, surface, offset_x, offset_y):
        """Bóng của thân xe trên mặt đất. Bóng tháp pháo đổ lên thân nên vẽ cùng tháp pháo."""
        dx, dy = TANK_SHADOW_OFFSET
        self.body_sprite.draw_shadow(surface, self.x - offset_x + dx, self.y - offset_y + dy, self.body_angle, int(255 * self.appear))

    def draw_bar(self, surface, offset_x, offset_y, height, ratio, color):
        """Vẽ một thanh (máu, năng lượng) nằm trên mép xe một khoảng height."""
        top = self.y - offset_y - self.size // 2 - height
        draw_bar(surface, self.x - offset_x, top, round(self.size * BAR_WIDTH_RATIO), ratio, color)
