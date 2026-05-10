import pygame
from settings import *

class Wall:
    def __init__(self, x, y, width, height):
        self.rect = pygame.Rect(x, y, width, height)

    def draw(self, surface, offset_x, offset_y):
        # Tạo một hình chữ nhật tạm thời trên màn hình dựa vào độ lệch Camera
        draw_rect = self.rect.move(-offset_x, -offset_y)
        pygame.draw.rect(surface, GRAY, draw_rect)