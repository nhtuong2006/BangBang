"""Những thứ người chơi đặt xuống đất: mìn và bẫy làm chậm."""
import math
import pygame
from settings import *
from assets import shared_sprite
from game_clock import game_clock
from ui import blit_center, smooth_image


class Mine:
    KIND = "mine"

    def __init__(self, x, y):
        self.x, self.y = x, y
        self.placed_at = game_clock.get_ticks()

    def is_expired(self):
        return game_clock.get_ticks() - self.placed_at > MINE_LIFESPAN

    def is_armed(self):
        return game_clock.get_ticks() - self.placed_at >= MINE_ARM_TIME

    def is_triggered(self, enemies):
        return self.is_armed() and any(math.dist((self.x, self.y), (e.x, e.y)) < e.size / 2 + MINE_TRIGGER for e in enemies)

    def draw(self, surface, offset_x, offset_y):
        lit = self.is_armed() and game_clock.get_ticks() // 300 % 2 == 0
        blit_center(surface, get_mine_image(lit), (self.x - offset_x, self.y - offset_y))


class Trap:
    KIND = "trap"

    def __init__(self, x, y):
        self.x, self.y = x, y
        self.placed_at = game_clock.get_ticks()

    def is_expired(self):
        return game_clock.get_ticks() - self.placed_at > TRAP_LIFESPAN

    def holds(self, enemy):
        return math.dist((self.x, self.y), (enemy.x, enemy.y)) < TRAP_RADIUS + enemy.size / 4

    def draw(self, surface, offset_x, offset_y):
        age = game_clock.get_ticks() - self.placed_at
        image = shared_sprite("trap", build_trap)
        # Hiện nhanh, thở nhẹ, tan dần trong giây cuối
        fade = min(1, age / 200, max(0, TRAP_LIFESPAN - age) / 1000)
        image.set_alpha(int(fade * (205 + 50 * math.sin(age / 260))))
        blit_center(surface, image, (self.x - offset_x, self.y - offset_y))


def get_mine_image(lit):
    def paint(big):
        s = big.get_width()
        middle = (s / 2, s / 2)
        for i in range(8):
            angle = math.pi * i / 4
            pygame.draw.circle(big, (26, 24, 26), (s / 2 + math.cos(angle) * s * 0.4, s / 2 + math.sin(angle) * s * 0.4), s * 0.08)
        pygame.draw.circle(big, (26, 24, 26), middle, s * 0.38)
        pygame.draw.circle(big, (196, 108, 34), middle, s * 0.32)
        pygame.draw.circle(big, (110, 58, 20), middle, s * 0.2)
        pygame.draw.circle(big, (255, 84, 60) if lit else (92, 26, 22), middle, s * 0.12)
    return shared_sprite(("mine", lit), lambda: smooth_image((34, 34), (26, 24, 26), paint))


def build_trap():
    def paint(big):
        s = big.get_width()
        middle = (s / 2, s / 2)
        pygame.draw.circle(big, (70, 214, 200, 44), middle, s * 0.49)
        for radius, alpha in ((0.485, 235), (0.33, 150), (0.17, 150)):
            pygame.draw.circle(big, (130, 240, 226, alpha), middle, s * radius, round(s * 0.011))
        for i in range(12): # Mạng lưới
            angle = math.pi * i / 6
            pygame.draw.line(big, (130, 240, 226, 110), middle, (s / 2 + math.cos(angle) * s * 0.48, s / 2 + math.sin(angle) * s * 0.48), round(s * 0.007))
    return smooth_image((2 * TRAP_RADIUS, 2 * TRAP_RADIUS), (130, 240, 226), paint)


def prepare():
    for lit in (True, False):
        get_mine_image(lit)
    shared_sprite("trap", build_trap)
