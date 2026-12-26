import pytest

from conftest import Keys


@pytest.mark.parametrize("state", ["START_MENU", "TANK_SELECT", "PLAYING", "PAUSED", "GAME_OVER", "VICTORY"])
def test_every_state_updates_and_draws(game, state):
    game.game_state = state
    game.update(Keys(), 16)
    game.draw()
