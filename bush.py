import pygame
from assets import load_image

class Bush:
    # CẬP NHẬT: Thêm tham số image_path để nhận tên file ảnh
    def __init__(self, x, y, width, height, image_path='bush1.png'):
        self.rect = pygame.Rect(x, y, width, height)
        self.image = load_image(image_path, (width, height))

    def draw(self, surface, offset_x, offset_y):
        draw_rect = self.rect.move(-offset_x, -offset_y)
        
        if self.image:
            surface.blit(self.image, draw_rect)
        else:
            pygame.draw.rect(surface, (20, 80, 20), draw_rect)
