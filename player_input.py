"""Đổi bàn phím và chuột thành Command."""
import math
import pygame
from command import Command
from settings import DEFAULT_TANK
from tanks import TANK_TYPES

MOVE_KEYS = (pygame.K_a, pygame.K_d, pygame.K_w, pygame.K_s, pygame.K_LEFT, pygame.K_RIGHT, pygame.K_UP, pygame.K_DOWN)
WATCHED_KEYS = MOVE_KEYS + (pygame.K_SPACE, pygame.K_e, pygame.K_q)
# Cửa sổ không còn nhận phím: chuyển sang cửa sổ khác hoặc bị thu nhỏ
FOCUS_LOST = (pygame.WINDOWFOCUSLOST, pygame.WINDOWMINIMIZED)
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
        self._stuck = set()         # Phím và nút chuột đang giữ lúc mất focus, chưa tính lại cho tới khi được nhả hoặc bấm mới

    def release(self):
        """Quên mọi thứ đang bấm. Nhả phím ở cửa sổ khác thì game không hề hay biết, nên không tin trạng thái đang giữ nữa."""
        self._pressed_fire = False
        self._pressed_slots = set()
        keys, buttons = pygame.key.get_pressed(), pygame.mouse.get_pressed()
        self._stuck = {key for key in WATCHED_KEYS if keys[key]} | {f"mouse {i + 1}" for i in range(3) if buttons[i]}

    def _is_held(self, name, is_down):
        if not is_down:
            self._stuck.discard(name)
        return is_down and name not in self._stuck

    def handle_event(self, event, playing=True):
        """Ghi lại các nút chỉ tính một lần mỗi lần bấm, kể cả khi bấm nhanh hơn một khung hình. Ngoài trận thì không ghi."""
        if event.type in FOCUS_LOST:
            self.release()
        elif event.type == pygame.MOUSEBUTTONDOWN:
            self._stuck.discard(f"mouse {event.button}")
        elif event.type == pygame.KEYDOWN:
            self._stuck.discard(event.key)
        if not playing:
            self._pressed_fire = False
            self._pressed_slots = set()
        elif event.type == pygame.MOUSEBUTTONDOWN:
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
        pressed, buttons = pygame.key.get_pressed(), pygame.mouse.get_pressed()
        keys = {key: self._is_held(key, pressed[key]) for key in WATCHED_KEYS}
        left, right = (self._is_held(f"mouse {i + 1}", buttons[i]) for i in (0, 2))
        command = held_command(keys, left or self._pressed_fire, aim, self._pressed_slots,
                               player.kind.get_slots(), right)
        self._pressed_fire = False
        self._pressed_slots = set()
        return command
