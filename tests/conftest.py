import os
import sys

# Phải đặt trước khi import pygame để chạy được trên máy không có màn hình
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pygame
import pytest

from settings import WIDTH, HEIGHT


class Keys:
    """Giả lập kết quả của pygame.key.get_pressed()."""

    def __init__(self, *pressed):
        self.pressed = set(pressed)

    def __getitem__(self, key):
        return key in self.pressed


@pytest.fixture(scope="session")
def screen():
    pygame.init()
    yield pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.quit()


@pytest.fixture
def game(screen):
    """Một ván đang PLAYING, không có tường và bụi cỏ để test không phụ thuộc bản đồ."""
    from main import Game

    g = Game(screen)
    g.walls = []
    g.bushes = []
    g.game_state = "PLAYING"
    return g
