import pygame
from settings import *
from assets import load_image

class Wall:
    def __init__(self, x, y, width, height):
        self.rect = pygame.Rect(x, y, width, height)
        self.image = None

        # Lấy cạnh nhỏ nhất của bức tường (chính là độ dày) làm kích thước 1 viên gạch
        tile_size = min(width, height)
        tile = load_image('wall.png', (tile_size, tile_size))
        if tile:
            self.image = pygame.Surface((width, height), pygame.SRCALPHA)
            self.image.fill((100, 70, 50)) # Lớp xi măng nền

            for x_pos in range(0, width, tile_size):
                for y_pos in range(0, height, tile_size):
                    self.image.blit(tile, (x_pos, y_pos))

    def draw(self, surface, offset_x, offset_y):
        draw_rect = self.rect.move(-offset_x, -offset_y)
        if self.image:
            surface.blit(self.image, draw_rect)
        else:
            pygame.draw.rect(surface, (180, 100, 50), draw_rect)
            pygame.draw.rect(surface, BLACK, draw_rect, 3)
