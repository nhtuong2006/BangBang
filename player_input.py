"""Đổi bàn phím và chuột thành Command."""
import math
import pygame
from command import Command, DASH, HOMING, SHIELD, SPREAD


def held_command(keys, firing=False, aim=None, skills=()):
    """Lệnh từ các phím đang giữ, cộng thêm các kỹ năng vừa bấm trong skills."""
    move_x = (keys[pygame.K_d] or keys[pygame.K_RIGHT]) - (keys[pygame.K_a] or keys[pygame.K_LEFT])
    move_y = (keys[pygame.K_s] or keys[pygame.K_DOWN]) - (keys[pygame.K_w] or keys[pygame.K_UP])
    used = set(skills)
    if keys[pygame.K_SPACE]: used.add(DASH)
    if keys[pygame.K_e]: used.add(SHIELD)
    return Command(move_x, move_y, aim=aim, fire=bool(firing), skills=frozenset(used))


class PlayerInput:
    def __init__(self):
        self._pressed_fire = False
        self._pressed_skills = set()

    def handle_event(self, event):
        """Ghi lại các nút chỉ tính một lần mỗi lần bấm, kể cả khi bấm nhanh hơn một khung hình."""
        if event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 1:
                self._pressed_fire = True
            elif event.button == 3:
                self._pressed_skills.add(HOMING)
        elif event.type == pygame.KEYDOWN and event.key == pygame.K_q:
            self._pressed_skills.add(SPREAD)

    def get_command(self, player, camera):
        mouse_x, mouse_y = pygame.mouse.get_pos()
        pivot_x, pivot_y = player.get_turret_pivot()
        aim = math.atan2(mouse_y + camera[1] - pivot_y, mouse_x + camera[0] - pivot_x)
        firing = pygame.mouse.get_pressed()[0] or self._pressed_fire
        command = held_command(pygame.key.get_pressed(), firing, aim, self._pressed_skills)
        self._pressed_fire = False
        self._pressed_skills = set()
        return command
