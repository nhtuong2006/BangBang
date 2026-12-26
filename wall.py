import random
import pygame
from settings import *
from assets import load_image, load_tinted
from maps import DEFAULT_MAP, MAPS

class Wall:
    def __init__(self, x, y, width, height):
        self.rect = pygame.Rect(x, y, width, height)
        self.image = None
        self.build_image(arrange_bricks([self.rect])[0], load_image('wall.png'))

    def build_image(self, bricks, tile):
        """Vẽ sẵn các viên gạch (tọa độ trên map) thành một ảnh. tile: ảnh một viên gạch, None thì tường chỉ có khung màu."""
        if tile is None:
            return
        rng = random.Random(str(tuple(self.rect))) # Tường nào cũng giữ nguyên hình mỗi lần chơi
        self.image = pygame.Surface(self.rect.size, pygame.SRCALPHA)
        for brick in bricks:
            turned = pygame.transform.rotate(tile, 90 * rng.randrange(4))
            self.image.blit(pygame.transform.smoothscale(turned, brick.size), brick.move(-self.rect.x, -self.rect.y))

    def draw(self, surface, offset_x, offset_y):
        draw_rect = self.rect.move(-offset_x, -offset_y)
        if self.image:
            surface.blit(self.image, draw_rect)
        else:
            pygame.draw.rect(surface, (180, 100, 50), draw_rect)
            pygame.draw.rect(surface, BLACK, draw_rect, 3)


def create_walls(game_map=MAPS[DEFAULT_MAP]):
    """Tường của một map. Chỗ hai tường đè lên nhau được chia gạch chung."""
    walls = [Wall(*rect) for rect in game_map.walls]
    tile = load_tinted(game_map.wall_image, game_map.wall_ramp)
    for wall, bricks in zip(walls, arrange_bricks([wall.rect for wall in walls])):
        wall.build_image(bricks, tile)
    return walls


def arrange_bricks(rects):
    """Chia mỗi bức tường thành các viên gạch nguyên vẹn, gần vuông nhất có thể.

    Chỗ hai tường đè lên nhau chỉ thuộc về một bức, để không viên nào bị che mất một phần.
    Trả về danh sách gạch của từng tường, theo đúng thứ tự của rects.
    """
    pieces = [[rect.copy()] for rect in rects] # Phần còn lại của từng tường
    for i, a in enumerate(rects):
        for j in range(i + 1, len(rects)):
            overlap = a.clip(rects[j])
            if not overlap.width or not overlap.height:
                continue
            # Chỉ cắt được bức tường nào bị đè hết cả bề dày
            loser = j if _spans_thickness(rects[j], overlap) else i
            pieces[loser] = [part for piece in pieces[loser] for part in _cut(piece, overlap)]
    return [[brick for piece in parts for brick in _split(piece)] for parts in pieces]

def _spans_thickness(rect, overlap):
    if rect.width >= rect.height:
        return overlap.height == rect.height
    return overlap.width == rect.width

def _cut(piece, overlap):
    """Bỏ phần overlap khỏi piece, còn lại nhiều nhất hai đoạn."""
    if not piece.colliderect(overlap):
        return [piece]
    if overlap.top <= piece.top and overlap.bottom >= piece.bottom:
        parts = [pygame.Rect(piece.left, piece.top, overlap.left - piece.left, piece.height),
                 pygame.Rect(overlap.right, piece.top, piece.right - overlap.right, piece.height)]
    else:
        parts = [pygame.Rect(piece.left, piece.top, piece.width, overlap.top - piece.top),
                 pygame.Rect(piece.left, overlap.bottom, piece.width, piece.bottom - overlap.bottom)]
    return [part for part in parts if part.width > 0 and part.height > 0]

def _split(piece):
    """Chia một đoạn tường theo chiều dài thành số viên gạch tròn."""
    horizontal = piece.width >= piece.height
    length, thickness = max(piece.size), min(piece.size)
    count = max(1, round(length / thickness))
    edges = [round(length * i / count) for i in range(count + 1)]
    if horizontal:
        return [pygame.Rect(piece.left + a, piece.top, b - a, piece.height) for a, b in zip(edges, edges[1:])]
    return [pygame.Rect(piece.left, piece.top + a, piece.width, b - a) for a, b in zip(edges, edges[1:])]
