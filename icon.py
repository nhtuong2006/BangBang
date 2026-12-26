"""Icon của game: xe tank người chơi trên nền xanh. Dùng cho cửa sổ và cho file .exe (xem tools/build_exe.py)."""
import pygame
from assets import load_image

DRAW_SIZE = 256


def build_icon(size=64):
    """Vẽ ở cỡ lớn từ ảnh gốc 256px rồi thu nhỏ."""
    image = pygame.Surface((DRAW_SIZE, DRAW_SIZE), pygame.SRCALPHA)
    pygame.draw.rect(image, (30, 58, 20), image.get_rect(), border_radius=52)
    pygame.draw.rect(image, (112, 164, 54), image.get_rect().inflate(-16, -16), border_radius=44)
    tank = pygame.Surface((DRAW_SIZE, DRAW_SIZE), pygame.SRCALPHA)
    body, turret = load_image("player_body.png"), load_image("player_turret.png")
    if body and turret:
        tank.blit(body, body.get_rect(center=(128, 128)))
        # Ảnh tháp pháo hướng sang phải, xoay cho nòng chỉ lên cùng hướng đầu xe
        turret = pygame.transform.rotate(turret, 90)
        tank.blit(turret, turret.get_rect(center=(128, 128)))
        tank = tank.subsurface(tank.get_bounding_rect())
        scale = 206 / max(tank.get_size())
        tank = pygame.transform.smoothscale(tank, (round(tank.get_width() * scale), round(tank.get_height() * scale)))
        image.blit(tank, tank.get_rect(center=(128, 128)))
    return image if size == DRAW_SIZE else pygame.transform.smoothscale(image, (size, size))
