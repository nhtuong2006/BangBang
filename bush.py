import random
import pygame
from settings import *
from assets import load_image, make_shadow, shared_sprite
from maps import DEFAULT_MAP, MAPS

class Bush:
    def __init__(self, x, y, width, height, image_path='bush1.png'):
        self.rect = pygame.Rect(x, y, width, height)
        self.image = load_image(image_path, (width, height))
        self.alpha = 255
        # Phần có lá chỉ chiếm một nửa ảnh, nằm ở giữa
        self.leaf_rect = self.rect.inflate(-width // 2, -height // 2)
        self.shadow_key = ("bush shadow", image_path, width, height)

    def update_alpha(self, visible_tanks):
        """Mờ dần khi có xe NHÌN THẤY ĐƯỢC ở trong. Không được truyền vào địch đang tàng hình: sẽ lộ vị trí."""
        occupied = any(self.leaf_rect.collidepoint(tank.x, tank.y) for tank in visible_tanks)
        if occupied:
            self.alpha = max(BUSH_FADED_ALPHA, self.alpha - BUSH_FADE_SPEED)
        else:
            self.alpha = min(255, self.alpha + BUSH_FADE_SPEED)

    def draw_shadow(self, surface, offset_x, offset_y):
        if self.image:
            shadow, margin = shared_sprite(self.shadow_key, lambda: make_shadow(self.image))
            dx, dy = TANK_SHADOW_OFFSET
            surface.blit(shadow, self.rect.move(dx - margin - offset_x, dy - margin - offset_y))

    def draw(self, surface, offset_x, offset_y):
        draw_rect = self.rect.move(-offset_x, -offset_y)
        if self.image:
            self.image.set_alpha(self.alpha)
            surface.blit(self.image, draw_rect)
        else:
            pygame.draw.rect(surface, (20, 80, 20), draw_rect)


def create_bushes(game_map=MAPS[DEFAULT_MAP]):
    return [Bush(*rect, random.choice(game_map.bush_images)) for rect in game_map.bushes]
