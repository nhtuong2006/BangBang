import pygame
import pytest

from conftest import Keys
from game_clock import game_clock
from item import Item
from settings import *

TYPES = ["HP", "MP", "STAR"]


def picture(item):
    surface = pygame.Surface((120, 120))
    surface.fill((80, 120, 40))
    item.draw(surface, item.x - 60, item.y - 60)
    return pygame.image.tobytes(surface, "RGB")


def badge_top(item):
    """Hàng pixel cao nhất bị thay đổi so với nền."""
    data = picture(item)
    return next(i for i in range(0, len(data), 3) if data[i:i + 3] != bytes((80, 120, 40))) // 360


@pytest.fixture
def clock(screen):
    game_clock.reset()
    yield game_clock
    game_clock.reset()


def test_each_type_has_its_own_badge(clock):
    assert len({picture(Item(500, 500, t)) for t in TYPES}) == 3


def test_badge_is_a_circle_not_a_box(clock):
    surface = pygame.Surface((120, 120), pygame.SRCALPHA)
    Item(500, 500, "HP").draw(surface, 440, 440)
    box = surface.get_bounding_rect()
    assert surface.get_at(box.topleft)[3] < 40


def test_item_bobs_but_its_position_stays(clock):
    item = Item(500, 500, "HP")
    tops = set()
    for _ in range(40):
        tops.add(badge_top(item))
        clock.tick(50)
    assert 3 <= max(tops) - min(tops) <= 10
    assert (item.x, item.y, item.size) == (500, 500, 24)


def test_item_blinks_only_in_the_last_seconds(clock):
    item = Item(500, 500, "HP")
    states = {}
    for _ in range(ITEM_LIFESPAN // 20):
        states.setdefault(clock.get_ticks() >= ITEM_LIFESPAN - ITEM_BLINK_TIME, set()).add(item.is_dimmed())
        clock.tick(20)
    assert states == {False: {False}, True: {False, True}}


def test_blinking_item_can_still_be_picked_up(game):
    game.player.hp = 20
    item = Item(game.player.x, game.player.y, "HP")
    item.spawn_time = -(ITEM_LIFESPAN - 500)
    game.items = [item]
    game.update(Keys(), 16)
    assert game.items == [] and game.player.hp == 70
