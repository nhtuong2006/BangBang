import pygame
from settings import *
from game_clock import game_clock

class Item:
    def __init__(self, x, y, item_type):
        self.x = x
        self.y = y
        self.item_type = item_type # Nhận 3 giá trị: "HP", "MP", "STAR"
        self.size = 24
        
        # Ghi nhận thời gian lúc item vừa rơi ra
        self.spawn_time = game_clock.get_ticks()
        self.lifespan = ITEM_LIFESPAN # Item tồn tại 10 giây (10000ms) trước khi biến mất

    def draw(self, surface, offset_x, offset_y):
        draw_x = self.x - offset_x
        draw_y = self.y - offset_y
        
        rect = pygame.Rect(draw_x - self.size//2, draw_y - self.size//2, self.size, self.size)
        
        # Chọn màu sắc theo loại vật phẩm
        if self.item_type == "HP":
            color = GREEN
        elif self.item_type == "MP":
            color = (0, 191, 255) # Xanh dương
        elif self.item_type == "STAR":
            color = (255, 215, 0) # Vàng kim (Gold)
        else:
            color = (255, 255, 255)
            
        # Vẽ nền hộp
        pygame.draw.rect(surface, color, rect)
        pygame.draw.rect(surface, BLACK, rect, 2) # Viền đen
        
        # Vẽ thêm ký hiệu nhỏ cho dễ nhận diện
        if self.item_type == "HP":
            # Chữ thập đỏ
            pygame.draw.line(surface, RED, (draw_x, draw_y - 8), (draw_x, draw_y + 8), 4)
            pygame.draw.line(surface, RED, (draw_x - 8, draw_y), (draw_x + 8, draw_y), 4)
        elif self.item_type == "MP":
            # Hình thoi ở giữa
            pygame.draw.polygon(surface, (255, 255, 255), [(draw_x, draw_y - 8), (draw_x + 8, draw_y), (draw_x, draw_y + 8), (draw_x - 8, draw_y)])
        elif self.item_type == "STAR":
            # Hình ngôi sao đơn giản (hoặc hình tròn trắng lõi)
            pygame.draw.circle(surface, (255, 255, 255), (int(draw_x), int(draw_y)), 6)
