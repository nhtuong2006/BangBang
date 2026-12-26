"""Tìm đường trên lưới ô vuông. Tường được nới rộng theo size của xe nên xe không kẹt góc."""
import functools
import heapq
import math
import pygame
from settings import *

STRAIGHT = GRID_SIZE
DIAGONAL = GRID_SIZE * math.sqrt(2)


class NavMap:
    """Lưới tìm đường của một bản đồ, mỗi size xe chỉ dựng lưới một lần rồi dùng chung."""

    def __init__(self, walls):
        self.walls = walls
        self._grids = {}

    def grid(self, size):
        if size not in self._grids:
            self._grids[size] = _build_grid(tuple(tuple(wall.rect) for wall in self.walls), size)
        return self._grids[size]


@functools.lru_cache(maxsize=16)
def _build_grid(wall_rects, size):
    """Bản đồ giống nhau thì dùng lại lưới cũ, chơi lại không phải dựng lại."""
    return NavGrid([pygame.Rect(rect) for rect in wall_rects], size)


class NavGrid:
    def __init__(self, wall_rects, size):
        half = size // 2
        # Tâm xe nằm trong các vùng này nghĩa là thân xe chạm tường
        self.blocked = [pygame.Rect(rect.left - half + 1, rect.top - half + 1,
                                    rect.width + 2 * half - 1, rect.height + 2 * half - 1) for rect in wall_rects]
        # Đường đi luôn cách tường thêm vài pixel: đi sát rạt thì sai số làm tròn làm xe vướng góc tường
        self.line_blocked = [rect.inflate(4, 4) for rect in self.blocked]
        self.bounds = pygame.Rect(half, half, MAP_WIDTH - size + 1, MAP_HEIGHT - size + 1)
        cells = [(c, r) for c in range(MAP_WIDTH // GRID_SIZE) for r in range(MAP_HEIGHT // GRID_SIZE)]
        self.free = {cell for cell in cells if self._has_room(*self.center(cell))}
        self.free_list = sorted(self.free) # Thứ tự cố định để kết quả ngẫu nhiên lặp lại được theo seed
        self.neighbors = {cell: self._find_neighbors(cell) for cell in self.free}

    @staticmethod
    def center(cell):
        return (cell[0] * GRID_SIZE + GRID_SIZE // 2, cell[1] * GRID_SIZE + GRID_SIZE // 2)

    def is_free(self, x, y):
        """Xe đặt tâm tại (x, y) nằm trọn trong map và không chạm tường."""
        return bool(self.bounds.collidepoint(x, y)) and pygame.Rect(x, y, 1, 1).collidelist(self.blocked) == -1

    def _has_room(self, x, y):
        return bool(self.bounds.collidepoint(x, y)) and pygame.Rect(x, y, 1, 1).collidelist(self.line_blocked) == -1

    def is_line_clear(self, start, end):
        """Xe đi thẳng từ start đến end mà không chạm tường."""
        return not any(rect.clipline(start, end) for rect in self.line_blocked)

    def can_walk(self, start, end):
        """Như is_line_clear nhưng chỉ xét tường thật, dùng khi xe đang áp sát tường (nằm trong phần chừa thêm)."""
        return not any(rect.clipline(start, end) for rect in self.blocked)

    def _find_neighbors(self, cell):
        c, r = cell
        result = []
        for dc in (-1, 0, 1):
            for dr in (-1, 0, 1):
                other = (c + dc, r + dr)
                if other == cell or other not in self.free:
                    continue
                if dc and dr:
                    # Không đi chéo cắt qua góc tường
                    if (c + dc, r) in self.free and (c, r + dr) in self.free:
                        result.append((other, DIAGONAL))
                else:
                    result.append((other, STRAIGHT))
        return result

    def random_point(self, rng):
        return self.center(rng.choice(self.free_list))

    def nearest_cell(self, point, reachable=False):
        """Ô trống gần point nhất. reachable: ưu tiên ô mà xe đi thẳng tới được."""
        c, r = int(point[0] // GRID_SIZE), int(point[1] // GRID_SIZE)
        nearby = [(c + dc, r + dr) for dc in range(-3, 4) for dr in range(-3, 4) if (c + dc, r + dr) in self.free]
        nearby.sort(key=lambda cell: math.dist(self.center(cell), point))
        if reachable:
            for cell in nearby:
                # Xe có thể đang áp sát tường nên chỉ xét tường thật, không tính phần chừa thêm
                if self.can_walk(point, self.center(cell)):
                    return cell
        if nearby:
            return nearby[0]
        return min(self.free_list, key=lambda cell: math.dist(self.center(cell), point), default=None)

    def find_path(self, start, goal):
        """A* từ start tới goal, trả về danh sách điểm cần đi qua, hoặc None nếu không có đường."""
        first = self.nearest_cell(start, reachable=True)
        last = self.nearest_cell(goal)
        if first is None or last is None:
            return None

        def estimate(cell):
            dc, dr = abs(cell[0] - last[0]), abs(cell[1] - last[1])
            return STRAIGHT * max(dc, dr) + (DIAGONAL - STRAIGHT) * min(dc, dr)

        cost = {first: 0}
        came_from = {}
        queue = [(estimate(first), first)]
        done = set()
        while queue:
            _, cell = heapq.heappop(queue)
            if cell == last:
                cells = [cell]
                while cell in came_from:
                    cell = came_from[cell]
                    cells.append(cell)
                return self._smooth([self.center(c) for c in reversed(cells)])
            if cell in done:
                continue
            done.add(cell)
            for other, step in self.neighbors[cell]:
                new_cost = cost[cell] + step
                if new_cost < cost.get(other, math.inf):
                    cost[other] = new_cost
                    came_from[other] = cell
                    heapq.heappush(queue, (new_cost + estimate(other), other))
        return None

    def _smooth(self, points):
        """Bỏ các điểm trung gian khi có thể đi thẳng, để xe không đi theo bậc thang."""
        result = [points[0]]
        i = 0
        while i < len(points) - 1:
            j = i + 1
            while j + 1 < len(points) and self.is_line_clear(points[i], points[j + 1]):
                j += 1
            result.append(points[j])
            i = j
        return result

    def points_within(self, start, max_cost):
        """Các điểm đi tới được với quãng đường không quá max_cost, gần nhất đứng trước."""
        first = self.nearest_cell(start, reachable=True)
        if first is None:
            return []
        cost = {first: 0}
        queue = [(0, first)]
        result = []
        done = set()
        while queue:
            current, cell = heapq.heappop(queue)
            if cell in done:
                continue
            done.add(cell)
            result.append(self.center(cell))
            for other, step in self.neighbors[cell]:
                new_cost = current + step
                if new_cost <= max_cost and new_cost < cost.get(other, math.inf):
                    cost[other] = new_cost
                    heapq.heappush(queue, (new_cost, other))
        return result
