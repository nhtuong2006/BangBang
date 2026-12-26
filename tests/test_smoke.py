import os
import subprocess
import sys

import pytest

from conftest import Keys


@pytest.mark.parametrize("state", ["START_MENU", "TANK_SELECT", "PLAYING", "PAUSED", "GAME_OVER", "VICTORY"])
def test_every_state_updates_and_draws(game, state):
    game.game_state = state
    game.update(Keys(), 16)
    game.draw()


def test_real_program_starts_and_quits(tmp_path):
    """Chạy main() từ đầu trong tiến trình riêng: ở đây chưa có cửa sổ nào được mở sẵn như trong các test khác."""
    script = ("import pygame, main\n"
              "real = main.Game.draw\n"
              "def draw(self):\n"
              "    real(self)\n"
              "    pygame.event.post(pygame.event.Event(pygame.QUIT))\n"
              "main.Game.draw = draw\n"
              "main.main()\n")
    env = {**os.environ, "APPDATA": str(tmp_path), "XDG_DATA_HOME": str(tmp_path), "HOME": str(tmp_path)}
    folder = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    result = subprocess.run([sys.executable, "-c", script], cwd=folder, env=env, capture_output=True, timeout=60)
    assert result.returncode == 0, result.stderr.decode(errors="replace")
