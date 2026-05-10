import pygame

class Bush:
    def __init__(self, x, y, width, height):
        # Lưu trữ vị trí và kích thước bụi cỏ
        self.rect = pygame.Rect(x, y, width, height)

    def draw(self, surface, offset_x, offset_y):
        draw_rect = self.rect.move(-offset_x, -offset_y)
        
        # Vẽ bụi cỏ màu xanh lá đậm
        pygame.draw.rect(surface, (24, 110, 24), draw_rect)
        
        # Vẽ viền màu xanh đen cho bụi cỏ có điểm nhấn
        pygame.draw.rect(surface, (10, 60, 10), draw_rect, 3)