"""Thẻ chọn map ở màn chọn tank. Ảnh thu nhỏ vẽ thẳng từ dữ liệu trong maps.py nên luôn đúng với map thật."""
import random
import pygame
from settings import *
from assets import shared_sprite
from bush import create_bushes
from maps import MAPS
from renderer import get_world
from ui import GOLD, PANEL_COLOR, TITLE_GOLD, TITLE_WHITE, blit_center, get_title, rounded_box
from wall import create_walls

AREA = pygame.Rect(27, 524, 646, 166)   # Chỗ của cả hàng thẻ, bên phải là các nút
CARD_GAP, CARD_WIDTH = 14, 206
VISIBLE_BORDER = 90                     # Phần viền ngoài hiện trong ảnh thu nhỏ


class MapCard:
    """Dùng như một nút bấm của Menu: có label, rect, action và draw."""

    def __init__(self, game_map, rect, action, is_selected):
        self.map, self.label, self.rect = game_map, game_map.name, rect
        self.action, self.is_selected = action, is_selected

    def draw(self, screen, hovered, pressed):
        screen.blit(self.get_image(hovered, self.is_selected()), self.rect.move(0, 2 if pressed else 0))

    def get_image(self, hovered, selected):
        return shared_sprite(("map card", self.map.id, self.rect.size, hovered, selected), lambda: self.build(hovered, selected))

    def build(self, hovered, selected):
        width, height = self.rect.size
        color = (46, 58, 44, 242) if selected else (34, 44, 38, 235) if hovered else (*PANEL_COLOR[:3], 225)
        border = GOLD if selected else (190, 206, 190, 220) if hovered else (120, 138, 122, 170)
        image = rounded_box(self.rect.size, 14, color, border, 3 if selected else 2).copy()
        space = pygame.Rect(10, 10, width - 20, height - 44)
        whole = get_picture_area()
        scale = min(space.width / whole.width, space.height / whole.height)
        thumbnail = get_thumbnail(self.map, (round(whole.width * scale), round(whole.height * scale)))
        place = thumbnail.get_rect(center=space.center)
        image.blit(thumbnail, place)
        pygame.draw.rect(image, (10, 14, 10), place, 1)
        name = get_title(self.map.name, 19, TITLE_GOLD if selected else TITLE_WHITE)
        if name.get_width() > width - 16:
            name = pygame.transform.smoothscale(name, (width - 16, name.get_height() * (width - 16) // name.get_width()))
        blit_center(image, name, (width // 2, height - 19))
        return image


def build_map_cards(choose, get_chosen):
    """Một thẻ cho mỗi map, xếp từ trái sang. Nhiều map thì thẻ hẹp lại."""
    count = len(MAPS)
    width = min(CARD_WIDTH, (AREA.width - CARD_GAP * (count - 1)) // count)
    return [MapCard(game_map, pygame.Rect(AREA.x + i * (width + CARD_GAP), AREA.y, width, AREA.height),
                    lambda name=name: choose(name), lambda name=name: get_chosen() == name)
            for i, (name, game_map) in enumerate(MAPS.items())]


def draw_map(game_map):
    """Ảnh cả map kèm viền ngoài, cỡ thật."""
    image = get_world(game_map).copy()
    for thing in create_walls(game_map) + create_bushes(game_map, random.Random(1)): # Random riêng để không làm lệch ván đấu
        thing.draw(image, -BORDER_SIZE, -BORDER_SIZE)
    return image


def get_picture_area():
    """Phần của ảnh cả map được đưa vào ảnh thu nhỏ: map và một ít viền ngoài."""
    return pygame.Rect(BORDER_SIZE, BORDER_SIZE, MAP_WIDTH, MAP_HEIGHT).inflate(2 * VISIBLE_BORDER, 2 * VISIBLE_BORDER)


def get_thumbnail(game_map, size):
    return shared_sprite(("map thumbnail", game_map.id, size),
                         lambda: pygame.transform.smoothscale(draw_map(game_map).subsurface(get_picture_area()), size))
