import pygame
from settings import *

class Explosion:
    def __init__(self, x, y, frames):
        # Lưu tọa độ trung tâm vụ nổ
        self.x = x
        self.y = y
        # Danh sách 8 Surface ảnh nổ
        self.frames = frames
        self.num_frames = len(frames)
        
        # Biến quản lý animation
        self.current_frame = 0
        # Thời gian (ms) giữa 2 frame, ví dụ 50ms cho nổ nhanh
        self.animation_speed = 50 
        self.elapsed = 0 # Thời gian đã hiện frame hiện tại
        
        # Cờ đánh dấu hiệu ứng đã kết thúc chưa
        self.is_finished = False

    def update(self, dt):
        """Chuyển frame nổ theo thời gian. Nhận dt để chạy được cả khi ván đấu đã kết thúc"""
        if self.is_finished:
            return

        self.elapsed += dt

        # Nếu đã đủ thời gian chờ giữa 2 frame
        if self.elapsed > self.animation_speed:
            self.elapsed = 0
            # Chuyển sang frame tiếp theo
            self.current_frame += 1
            
            # Nếu đã chạy qua hết 8 frame
            if self.current_frame >= self.num_frames:
                self.current_frame = self.num_frames - 1 # Giữ ở frame cuối cùng
                self.is_finished = True # Đánh dấu kết thúc để xóa

    def draw(self, surface, offset_x, offset_y):
        """Vẽ frame nổ hiện tại lên màn hình (có tính đến camera)"""
        if self.is_finished or not self.frames:
            return

        # Tính toán tọa độ vẽ dựa trên camera
        draw_x = int(self.x - offset_x)
        draw_y = int(self.y - offset_y)
        
        # Lấy ảnh frame hiện tại
        image = self.frames[self.current_frame]
        
        # Căn chỉnh để tâm ảnh nổ trùng với tâm xe tank
        rect = image.get_rect(center=(draw_x, draw_y))
        
        surface.blit(image, rect)

class TrackMark:
    def __init__(self, x, y, angle_deg, image):
        self.x = x
        self.y = y
        # Xoay ảnh vệt bánh xe theo hướng di chuyển
        rotated = pygame.transform.rotozoom(image, -angle_deg, 1)
        # Phần lớn ảnh là khoảng trống: cắt bỏ để mỗi khung hình vẽ nhanh hơn
        area = rotated.get_bounding_rect()
        self.image = rotated.subsurface(area)
        self.rect = area.move(rotated.get_rect(center=(self.x, self.y)).topleft)
        
        self.alpha = 150        # Độ đậm ban đầu (Cao nhất là 255)
        self.fade_speed = 1.5   # Tốc độ mờ dần (Số càng to mờ càng nhanh)
        self.is_finished = False

    def update(self):
        """Làm mờ vệt bánh xe theo thời gian"""
        self.alpha -= self.fade_speed
        if self.alpha <= 0:
            self.alpha = 0
            self.is_finished = True
        else:
            self.image.set_alpha(int(self.alpha))

    def draw(self, surface, offset_x, offset_y):
        """Vẽ vệt bánh lên nền đất"""
        if not self.is_finished:
            draw_x = self.rect.x - offset_x
            draw_y = self.rect.y - offset_y
            surface.blit(self.image, (draw_x, draw_y))

def turn_towards(current, target, max_step):
    """Xoay góc current về phía target theo đường ngắn nhất, tối đa max_step độ."""
    diff = (target - current + 180) % 360 - 180
    return current + max(-max_step, min(max_step, diff))

def rotate_body(image, angle_deg):
    """Xoay ảnh thân xe về hướng angle_deg (0 = sang phải, 90 = xuống dưới).

    Ảnh gốc hướng lên trên nên phải bù thêm 90 độ. Luôn trả về Surface mới.
    """
    return pygame.transform.rotozoom(image, -angle_deg - 90, 1)
