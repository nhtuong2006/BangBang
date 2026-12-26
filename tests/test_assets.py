import pygame
import pytest

import bullet
import enemy
import tank
import wall


def count_disk_loads(monkeypatch):
    loads = []
    real_load = pygame.image.load
    monkeypatch.setattr(pygame.image, "load", lambda path, *a: loads.append(path) or real_load(path, *a))
    return loads


def test_images_load_from_any_working_directory(screen, tmp_path, monkeypatch):
    import assets

    assets.clear_cache()
    monkeypatch.chdir(tmp_path)
    assert assets.load_image("player_body.png", (80, 80)).get_size() == (80, 80)


def test_missing_image_returns_none(screen):
    import assets

    assert assets.load_image("khong_ton_tai.png") is None


@pytest.mark.parametrize("create", [
    lambda: bullet.Bullet(0, 0, 0),
    lambda: bullet.HomingBullet(0, 0, 0),
    lambda: bullet.SniperBullet(0, 0, 0),
    lambda: enemy.EnemyTank(0, 0),
    lambda: enemy.SniperEnemy(0, 0),
    lambda: enemy.KamikazeEnemy(0, 0),
    lambda: tank.Tank(0, 0),
    lambda: wall.Wall(0, 0, 400, 80),
])
def test_second_object_does_not_read_disk(screen, monkeypatch, create):
    create()
    loads = count_disk_loads(monkeypatch)
    create()
    assert loads == []


def test_sniper_turret_uses_sniper_proportions(screen):
    sniper = enemy.SniperEnemy(0, 0)
    assert sniper.turret_sprite.image.get_size() == (104, 104) # 80 * 1.3, giữ tỉ lệ vuông của ảnh gốc


def test_everything_still_draws_without_images(game, monkeypatch):
    import assets
    from main import Game

    def missing(path, *args):
        raise FileNotFoundError(path)

    assets.clear_cache()
    monkeypatch.setattr(pygame.image, "load", missing)
    try:
        g = Game(game.screen)
        g.game_state = "PLAYING"
        g.enemies = [enemy.EnemyTank(900, 900), enemy.SniperEnemy(900, 1100), enemy.KamikazeEnemy(1100, 900)]
        g.player_bullets = [bullet.Bullet(1000, 1000, 0), bullet.HomingBullet(1000, 1000, 0)]
        g.enemy_bullets = [bullet.SniperBullet(1000, 1000, 0)]
        g.draw()
    finally:
        assets.clear_cache()
