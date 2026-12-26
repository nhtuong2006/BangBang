import os
import random
import sys

# Phải đặt trước khi import pygame để chạy được trên máy không có màn hình
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pygame
import pytest

from player_input import held_command
from settings import RESUME_COUNTDOWN, WIDTH, HEIGHT


class _Held(set):
    def __getitem__(self, key):
        return key in self


def Keys(*pressed, firing=False):
    """Lệnh của người chơi khi đang giữ các phím này, đi qua đúng bộ đổi phím của game."""
    return held_command(_Held(pressed), firing)


@pytest.fixture(scope="session")
def screen():
    pygame.init()
    yield pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.quit()


@pytest.fixture
def game(screen):
    """Một ván đang PLAYING, không có tường và bụi cỏ để test không phụ thuộc bản đồ."""
    from main import Game

    g = Game(screen, random.Random(1))
    g.walls = []
    g.bushes = []
    g.game_state = "PLAYING"
    return g


def finish_countdown(game):
    """Chơi tiếp từ tạm dừng thì phải chờ đếm xong 3-2-1."""
    assert game.game_state == "COUNTDOWN"
    game.update(Keys(), RESUME_COUNTDOWN)
    assert game.game_state == "PLAYING"
