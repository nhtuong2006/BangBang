"""Nạp ảnh và cache lại để mỗi file chỉ đọc từ ổ đĩa một lần, mỗi góc xoay chỉ tính một lần."""
import math
import os
import pygame
from settings import SHADOW_ALPHA, WHITE

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

ANGLE_STEP = 2 # Ảnh xoay được làm tròn tới số độ này để dùng lại

_cache = {}
_sprites = {}


def load_image(name, size=None, alpha=True):
    """Trả về ảnh (đã co giãn theo size nếu có), hoặc None nếu thiếu file.

    Surface trả về được dùng chung: không vẽ đè hay set_alpha lên nó, hãy copy trước.
    """
    key = (name, size, alpha)
    if key not in _cache:
        if size is None:
            _cache[key] = _read(name, alpha)
        else:
            original = load_image(name, None, alpha)
            _cache[key] = pygame.transform.smoothscale(original, size) if original else None
    return _cache[key]


def _read(name, alpha):
    try:
        image = pygame.image.load(os.path.join(BASE_DIR, name))
    except FileNotFoundError:
        print(f"Cảnh báo: Không tìm thấy ảnh {name}, dùng hình vẽ dự phòng.")
        return None
    return image.convert_alpha() if alpha else image.convert()


def _angle_key(angle_deg):
    return round(angle_deg / ANGLE_STEP) * ANGLE_STEP % 360


def rotate_image(image, angle_deg):
    """Xoay ảnh vốn hướng sang phải về hướng angle_deg (0 = phải, 90 = xuống dưới)."""
    return pygame.transform.rotozoom(image, -angle_deg, 1)


def make_glow(radius, color):
    """Quầng sáng tròn trên nền đen, vẽ bằng BLEND_RGB_ADD. Được cache theo bán kính và màu."""
    def create():
        small = pygame.Surface((64, 64), 0, 32)
        for i in range(64):
            for j in range(64):
                strength = max(0.0, 1 - math.hypot(i - 31.5, j - 31.5) / 32) ** 2
                small.set_at((i, j), [int(c * strength) for c in color])
        return pygame.transform.smoothscale(small, (2 * radius, 2 * radius))
    return shared_sprite(("glow", radius, tuple(color)), create)


def make_shadow(image):
    """Bóng đen mềm viền theo hình của ảnh. Trả về (ảnh bóng, phần lề thêm ở mỗi cạnh)."""
    margin = 6
    width, height = image.get_width() + 2 * margin, image.get_height() + 2 * margin
    shadow = pygame.Surface((width, height), pygame.SRCALPHA)
    image.set_alpha(255)
    shadow.blit(image, (margin, margin))
    shadow.fill((0, 0, 0, SHADOW_ALPHA), special_flags=pygame.BLEND_RGBA_MULT)
    # Thu nhỏ rồi phóng to để viền mềm đi
    blurred = pygame.transform.smoothscale(shadow, (max(1, width // 3), max(1, height // 3)))
    return pygame.transform.smoothscale(blurred, (width, height)), margin


class Sprite:
    """Ảnh xoay được quanh một điểm trục, có cache theo góc."""

    def __init__(self, image, pivot=None, rotate=rotate_image):
        self.image = image
        self.rotate = rotate
        width, height = image.get_size()
        pivot = self.pivot = pivot or (width / 2, height / 2)
        # Từ trục tới tâm ảnh, tính theo ảnh chưa xoay
        self.to_center = (width / 2 - pivot[0], height / 2 - pivot[1])
        self._rotated = {}
        self._shadows = {}
        self._tinted = {}

    def draw_shadow(self, surface, x, y, angle_deg, alpha=255):
        image, left, top = self.get_rotated(angle_deg)
        key = _angle_key(angle_deg)
        if key not in self._shadows:
            self._shadows[key] = make_shadow(image)
        shadow, margin = self._shadows[key]
        shadow.set_alpha(alpha)
        surface.blit(shadow, (round(x + left - margin), round(y + top - margin)))

    def draw_tinted(self, surface, x, y, angle_deg, color, alpha):
        """Vẽ hình bóng một màu của ảnh, dùng cho chớp trắng khi trúng đạn và bóng mờ khi lướt."""
        image, left, top = self.get_rotated(angle_deg)
        key = (_angle_key(angle_deg), color)
        if key not in self._tinted:
            image.set_alpha(255)
            tinted = image.copy()
            tinted.fill((0, 0, 0, 255), special_flags=pygame.BLEND_RGBA_MULT)
            tinted.fill((*color, 0), special_flags=pygame.BLEND_RGBA_ADD)
            self._tinted[key] = tinted
        self._tinted[key].set_alpha(alpha)
        surface.blit(self._tinted[key], (round(x + left), round(y + top)))

    def get_rotated(self, angle_deg):
        """Trả về (ảnh đã xoay, độ lệch từ trục tới góc trên bên trái của ảnh)."""
        key = _angle_key(angle_deg)
        if key not in self._rotated:
            image = self.rotate(self.image, key)
            cos, sin = math.cos(math.radians(key)), math.sin(math.radians(key))
            dx, dy = self.to_center
            center_x, center_y = dx * cos - dy * sin, dx * sin + dy * cos
            self._rotated[key] = (image, center_x - image.get_width() / 2, center_y - image.get_height() / 2)
        return self._rotated[key]

    def draw(self, surface, x, y, angle_deg, alpha=255):
        """Vẽ sao cho điểm trục nằm đúng tại (x, y)."""
        image, left, top = self.get_rotated(angle_deg)
        image.set_alpha(alpha)
        surface.blit(image, (round(x + left), round(y + top)))


def shared_sprite(key, create):
    """Dùng chung một Sprite cho mọi vật giống nhau, nhờ đó các góc đã xoay cũng được dùng lại."""
    if key not in _sprites:
        _sprites[key] = create()
    return _sprites[key]


def recolor(image, ramp, stretch=False):
    """Bản sao tô lại theo độ sáng: chỗ tối lấy màu đầu của ramp, chỗ sáng lấy màu cuối. Giữ nguyên độ trong suốt.

    stretch: kéo giãn độ sáng cho ảnh dùng hết dải màu, kể cả khi ảnh gốc gần như một màu (gạch nền).
    """
    result = image.copy()
    low, high = 0, 255
    if stretch:
        lights = sorted(0.3 * r + 0.59 * g + 0.11 * b for r, g, b, alpha in
                        (image.get_at((x, y)) for x in range(0, image.get_width(), 2) for y in range(0, image.get_height(), 2)) if alpha > 200)
        low, high = lights[len(lights) // 50], lights[-1 - len(lights) // 50] # Bỏ vài điểm lạc lõng ở hai đầu
    for x in range(image.get_width()):
        for y in range(image.get_height()):
            r, g, b, alpha = image.get_at((x, y))
            light = max(0.0, min(1.0, (0.3 * r + 0.59 * g + 0.11 * b - low) / max(1, high - low)))
            position = light * (len(ramp) - 1)
            i = min(int(position), len(ramp) - 2)
            mixed = [int(c + (d - c) * (position - i)) for c, d in zip(ramp[i], ramp[i + 1])]
            result.set_at((x, y), (*mixed, alpha))
    return result


def load_tinted(name, ramp=None, size=None, alpha=True):
    """Ảnh gốc, hoặc bản tô lại theo ramp. None nếu thiếu file. Dùng chung như load_image."""
    image = load_image(name, size, alpha)
    if image is None or ramp is None:
        return image
    return shared_sprite(("tinted", name, ramp, size, alpha), lambda: recolor(image, ramp, stretch=True))


def _load_cropped(name):
    original = load_image(name)
    return original.subsurface(original.get_bounding_rect()) if original else None


def load_bullet_sprite(name, length, ramp):
    """Cắt bỏ viền trong suốt, tô lại màu rồi phóng theo chiều dài, giữ nguyên tỉ lệ. None nếu thiếu ảnh."""
    def create():
        cropped = _load_cropped(name)
        if cropped is None:
            return None
        height = max(1, round(length * cropped.get_height() / cropped.get_width()))
        return Sprite(pygame.transform.smoothscale(recolor(cropped, ramp), (length, height)))
    return shared_sprite(("bullet", name, length, ramp), create)


def load_dart_sprite(name, size, outline, ramp, edge_color):
    """Đạn có góc cạnh: ảnh đạn tô lại màu, cắt theo hình outline (tọa độ 0..1) và có viền tối dày."""
    def create():
        scale = 6
        width, height = size[0] * scale, size[1] * scale
        border = 9 # Bề rộng viền trên ảnh to
        points = [(border / 2 + x * (width - border), border / 2 + y * (height - border)) for x, y in outline]

        mask = pygame.Surface((width, height), pygame.SRCALPHA)
        pygame.draw.polygon(mask, WHITE, points)
        big = pygame.Surface((width, height), pygame.SRCALPHA)
        big.fill(ramp[len(ramp) // 2])
        cropped = _load_cropped(name)
        if cropped:
            big.blit(pygame.transform.smoothscale(recolor(cropped, ramp), (width, height)), (0, 0))
        big.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
        for start, end in zip(points, points[1:] + points[:1]):
            pygame.draw.line(big, edge_color, start, end, border)
            pygame.draw.circle(big, edge_color, start, border / 2)
        return Sprite(pygame.transform.smoothscale(big, size))
    return shared_sprite(("dart", name, size), create)


def clear_cache():
    _cache.clear()
    _sprites.clear()
