import pygame

class Bush:
    # CẬP NHẬT: Thêm tham số image_path để nhận tên file ảnh
    def __init__(self, x, y, width, height, image_path='bush1.png'):
        self.rect = pygame.Rect(x, y, width, height)
        self.using_sprites = False
        try:
            # Nạp bức ảnh dựa theo tên được truyền vào
            raw_image = pygame.image.load(image_path).convert_alpha()
            self.image = pygame.transform.scale(raw_image, (width, height))
            self.using_sprites = True
        except FileNotFoundError:
            pass

    def draw(self, surface, offset_x, offset_y):
        draw_rect = self.rect.move(-offset_x, -offset_y)
        
        if self.using_sprites:
            surface.blit(self.image, draw_rect)
        else:
            pygame.draw.rect(surface, (20, 80, 20), draw_rect)