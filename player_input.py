"""Đổi bàn phím và chuột thành Command."""
import math
import pygame
from command import Command
from settings import DEFAULT_TANK
from tanks import TANK_TYPES

DEFAULT_SLOTS = TANK_TYPES[DEFAULT_TANK].get_slots()


def held_command(keys, firing=False, aim=None, pressed=(), slots=DEFAULT_SLOTS, right_button=False):
    """Lệnh từ các phím đang giữ, cộng thêm các phím kỹ năng vừa bấm. slots: phím -> kỹ năng của tank đang lái."""
    move_x = (keys[pygame.K_d] or keys[pygame.K_RIGHT]) - (keys[pygame.K_a] or keys[pygame.K_LEFT])
    move_y = (keys[pygame.K_s] or keys[pygame.K_DOWN]) - (keys[pygame.K_w] or keys[pygame.K_UP])
    used = set(pressed)
    if keys[pygame.K_SPACE]: used.add("SPACE")
    if keys[pygame.K_e]: used.add("E")
    held = {"SPACE": keys[pygame.K_SPACE], "E": keys[pygame.K_e], "Q": keys[pygame.K_q], "RMB": right_button}
    return Command(move_x, move_y, aim=aim, fire=bool(firing), skills=frozenset(slots[slot] for slot in used),
                   held=frozenset(slots[slot] for slot, down in held.items() if down))


class PlayerInput:
    def __init__(self):
        self._pressed_fire = False
        self._pressed_slots = set()

    def handle_event(self, event):
        """Ghi lại các nút chỉ tính một lần mỗi lần bấm, kể cả khi bấm nhanh hơn một khung hình."""
        if event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 1:
                self._pressed_fire = True
            elif event.button == 3:
                self._pressed_slots.add("RMB")
        elif event.type == pygame.KEYDOWN and event.key == pygame.K_q:
            self._pressed_slots.add("Q")

    def get_command(self, player, camera):
        mouse_x, mouse_y = pygame.mouse.get_pos()
        pivot_x, pivot_y = player.get_turret_pivot()
        aim = math.atan2(mouse_y + camera[1] - pivot_y, mouse_x + camera[0] - pivot_x)
        left, _, right = pygame.mouse.get_pressed()
        command = held_command(pygame.key.get_pressed(), left or self._pressed_fire, aim, self._pressed_slots,
                               player.kind.get_slots(), right)
        self._pressed_fire = False
        self._pressed_slots = set()
        return command
