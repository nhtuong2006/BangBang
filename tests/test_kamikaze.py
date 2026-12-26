import pytest

from bullet import Bullet
from conftest import Keys
from enemy import EnemyTank, KamikazeEnemy
from item import Item
from settings import *


def ram_player(game):
    game.enemies.append(KamikazeEnemy(game.player.x + 50, game.player.y))
    game.update(Keys(), 16)


def test_kamikaze_damages_player(game):
    ram_player(game)
    assert game.player.hp == PLAYER_MAX_HP - KAMIKAZE_DAMAGE


@pytest.mark.parametrize("protection", ["is_shielded", "is_invincible"])
def test_protection_blocks_kamikaze(game, protection):
    setattr(game.player, protection, True)
    ram_player(game)
    assert game.player.hp == PLAYER_MAX_HP
    assert game.enemies == []


def test_kamikaze_impact_creates_explosion(game):
    ram_player(game)
    assert len(game.explosions) == 1


def test_self_destruct_counts_as_kill_without_score(game):
    ram_player(game)
    assert game.enemies_killed == 1
    assert game.score == 0


def test_shooting_kamikaze_still_gives_score(game):
    kamikaze = KamikazeEnemy(500, 500)
    kamikaze.hp = 1
    game.enemies.append(kamikaze)
    game.player_bullets.append(Bullet(500, 500, 0))
    game.update(Keys(), 16)
    assert game.score == SCORE_PER_KILL


def test_kamikaze_outruns_player_but_not_dash(screen):
    speed = KamikazeEnemy(0, 0).speed
    assert PLAYER_SPEED < speed < PLAYER_SPEED * DASH_SPEED_MULTIPLIER
    assert EnemyTank(0, 0).speed == ENEMY_SPEED


def last_wave(game):
    """Đợt cuối, không còn địch nào chờ ra."""
    game.waves.number = len(WAVES)
    game.waves.queue.clear()


def test_dying_to_last_kamikaze_is_game_over(game):
    last_wave(game)
    game.player.hp = 1
    ram_player(game)
    assert game.player.hp == 0
    assert game.game_state == "GAME_OVER"


def test_surviving_last_kamikaze_is_victory(game):
    last_wave(game)
    ram_player(game)
    assert game.game_state == "VICTORY"


def test_killing_last_enemy_in_the_frame_player_dies_is_game_over(game):
    last_wave(game)
    game.player.hp = 1
    last = EnemyTank(500, 500)
    last.hp = 1
    game.enemies.append(last)
    game.player_bullets.append(Bullet(500, 500, 0))
    ram_player(game)
    assert game.game_state == "GAME_OVER"


def test_health_item_does_not_revive_dead_player(game):
    game.player.hp = 1
    game.items.append(Item(game.player.x, game.player.y, "HP"))
    ram_player(game)
    assert game.player.hp == 0
    assert game.game_state == "GAME_OVER"
