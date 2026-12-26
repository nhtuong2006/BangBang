"""AI của địch: nhìn thế giới và trả về Command. Không vẽ gì để dễ test.

Khác biệt giữa các loại địch (tầm nhìn, tầm bắn, có rút lui không...) là thuộc tính
của lớp tank trong enemy.py, nên thêm loại mới không cần sửa file này.
"""
import math
from dataclasses import dataclass
import pygame
from command import BOOST, Command
from effects import turn_towards
from pathfinding import NavMap
from settings import *

PATROL = "PATROL"       # Đi giữa các điểm ngẫu nhiên
CHASE = "CHASE"         # Thấy người chơi, đuổi tới tầm bắn
ATTACK = "ATTACK"       # Trong tầm và không vướng tường: bắn
SEARCH = "SEARCH"       # Mất dấu, tìm quanh vị trí thấy lần cuối
RETREAT = "RETREAT"     # Yếu máu, núp sau tường một lúc

ARRIVE_DISTANCE = 20    # Coi như đã tới nơi
WAYPOINT_DISTANCE = 8
BOXED_IN_TIME = 400     # Bị vướng cả hai bên trong chừng này ms thì đứng yên
HOLD_TIME = 1000
SPOT_DISTANCE = 1       # Chỗ bắn của boss có khi rất hẹp nên phải tới sát
LOOK_AHEAD = 24         # Khoảng kiểm tra trước khi bước ngang lúc đang bắn


@dataclass
class World:
    """Những gì AI cần biết về ván đấu trong một khung hình."""
    player: object
    walls: list
    nav: NavMap
    now: float
    view: pygame.Rect # Khung nhìn của người chơi, theo tọa độ trong map


def can_see(tank, player, walls):
    distance = math.hypot(player.x - tank.x, player.y - tank.y)
    if distance > tank.SIGHT_RANGE:
        return False
    if player.is_concealed() and distance >= BUSH_SPOT_RANGE:
        return False
    return not any(wall.rect.clipline(tank.x, tank.y, player.x, player.y) for wall in walls)


def is_in_view(tank, view):
    """Toàn bộ thân xe hiện trên màn hình người chơi. Ở ngoài mà bắn thì người chơi không có cách nào né."""
    return view.contains(tank.get_rect())


def aim_at(tank, player):
    """Góc và khoảng cách từ chỗ bắn (thường là trục tháp pháo) tới người chơi."""
    x, y = tank.get_aim_origin()
    return math.atan2(player.y - y, player.x - x), math.hypot(player.x - x, player.y - y)


def is_shot_clear(tank, player, angle_rad, walls):
    """Đạn bắn theo góc này tới được chỗ người chơi mà không quẹt tường (tính cả bề rộng viên đạn)."""
    return is_path_clear(tank.get_aim_origin(), player, angle_rad, walls)


def is_path_clear(start, player, angle_rad, walls, margin=0):
    x, y = start
    distance = math.hypot(player.x - x, player.y - y) - player.size // 2 - BULLET_RADIUS
    if distance <= 0:
        return True
    end = (x + math.cos(angle_rad) * distance, y + math.sin(angle_rad) * distance)
    width = 2 * (BULLET_RADIUS + margin) + 2
    return not any(wall.rect.inflate(width, width).clipline((x, y), end) for wall in walls)


class BotBrain:
    def __init__(self, tank, rng, difficulty):
        self.tank = tank
        self.rng = rng
        self.reaction = difficulty["reaction"]
        self.max_aim_error = difficulty["aim_error"]
        self.state = PATROL

        self.sees_player = False
        self.seen_since = 0             # Bắt đầu thấy người chơi từ lúc nào
        self.last_seen = None

        self.goal = None                # Điểm muốn tới khi PATROL, SEARCH, RETREAT
        self.search_center = None
        self.search_until = None        # None = chưa tới nơi cần tìm
        self.retreat_until = 0
        self.has_retreated = False
        self.next_cover_check = 0

        self.path = []
        self.path_goal = None
        self.next_path_time = None      # Ngẫu nhiên ở lần đầu để các bot không cùng tính một lúc
        self.detour = None              # Điểm tạm để thoát ra khi bị kẹt
        self.detour_until = 0
        self.anchor = (tank.x, tank.y)  # Để phát hiện đứng yên
        self.anchor_time = None

        self.firing_spot = None         # Chỗ đứng bắn tới người chơi, chỉ dùng cho xe HUNTS
        self.next_spot_time = 0

        self.strafe_side = rng.choice((-1, 1))
        self.next_strafe_flip = 0
        self.last_blocked = -math.inf   # Lần gần nhất phải đổi hướng đi ngang vì vướng
        self.hold_until = 0             # Hai bên đều vướng: đứng yên mà bắn tới lúc này
        self.aim_error = self.roll_aim_error()
        self.aimed_shot = tank.last_shot_time # Phát bắn gần nhất đã tính độ lệch

    # ------------------------------------------------------------------
    def think(self, world):
        if self.next_path_time is None:
            self.next_path_time = world.now + self.rng.uniform(0, PATH_INTERVAL)
            self.anchor_time = world.now

        self.look(world)
        self.update_state(world)
        move = self.choose_move(world)
        self.watch_for_stuck(move, world)
        aim, fire = self.choose_aim(move, world)
        _, distance = aim_at(self.tank, world.player)
        return Command(*move, aim=aim, aim_distance=distance if fire else None, fire=fire,
                       skills=frozenset({BOOST}) if self.tank.RAMS and self.state == ATTACK else frozenset())

    def on_hit(self, bullet, now):
        """Bị bắn trúng khi chưa thấy ai: đi tìm ngược theo hướng đạn."""
        if self.sees_player or self.state == RETREAT:
            return
        speed = math.hypot(bullet.dx, bullet.dy)
        self.start_search((self.tank.x - bullet.dx / speed * HIT_SEARCH_DISTANCE,
                           self.tank.y - bullet.dy / speed * HIT_SEARCH_DISTANCE))

    # --- Nhìn và chuyển trạng thái ---
    def look(self, world):
        saw_player = self.sees_player
        self.sees_player = (can_see(self.tank, world.player, world.walls)
                            or (self.tank.HUNTS and not world.player.is_concealed()))
        if self.sees_player:
            self.last_seen = (world.player.x, world.player.y)
            if not saw_player:
                self.seen_since = world.now

    def update_state(self, world):
        if self.state == RETREAT:
            found_in_cover = self.goal is None and self.sees_player
            if world.now < self.retreat_until and not found_in_cover:
                return
            self.start_search(self.last_seen) # Quay lại đánh

        if self.sees_player:
            if self.start_retreat(world):
                return
            self.state = ATTACK if self.can_attack(world) else CHASE
        elif self.state in (CHASE, ATTACK):
            self.start_search(self.last_seen)
        elif self.state == SEARCH and self.search_until is not None and world.now >= self.search_until:
            self.state = PATROL
            self.goal = None

    def can_attack(self, world):
        tank, player = self.tank, world.player
        dx, dy = player.x - tank.x, player.y - tank.y
        # Đã khóa mục tiêu thì người chơi lùi thêm vài pixel không làm hủy phát bắn
        if math.hypot(dx, dy) > tank.ATTACK_RANGE and tank.locked_angle is None:
            return False
        return tank.RAMS or (is_in_view(tank, world.view)
                             and is_shot_clear(tank, player, aim_at(tank, player)[0], world.walls))

    def start_search(self, point):
        self.state = SEARCH
        self.goal = self.search_center = point
        self.search_until = None

    def start_retreat(self, world):
        tank = self.tank
        if not tank.CAN_RETREAT or self.has_retreated or tank.hp / tank.max_hp >= RETREAT_HP_RATIO:
            return False
        if world.now < self.next_cover_check:
            return False
        self.next_cover_check = world.now + PATH_INTERVAL
        player = (world.player.x, world.player.y)
        for point in self.grid(world).points_within((tank.x, tank.y), RETREAT_RANGE):
            # Thu nhỏ tường một chút để chỗ núp khuất hẳn, không phải khuất sát mép
            if any(wall.rect.inflate(-20, -20).clipline(player, point) for wall in world.walls):
                self.state = RETREAT
                self.goal = point
                self.retreat_until = world.now + RETREAT_DURATION
                self.has_retreated = True
                self.path = []
                return True
        return False # Không có chỗ khuất ở gần thì đánh tiếp

    # --- Di chuyển ---
    def grid(self, world):
        return world.nav.grid(self.tank.size)

    def choose_move(self, world):
        """Hướng muốn đi trong khung hình này, (0, 0) nếu muốn đứng yên."""
        if self.tank.is_rooted():
            return (0, 0)
        if self.detour is not None:
            if world.now < self.detour_until and not self.is_at(self.detour):
                return self.direction_to(self.detour)
            self.detour = None

        if self.state == ATTACK and not self.tank.RAMS:
            return self.strafe(world)
        if self.state == CHASE and self.tank.HUNTS:
            return self.go_to_firing_spot(world)
        if self.state in (CHASE, ATTACK):
            return self.navigate((world.player.x, world.player.y), world) or (0, 0)

        if self.goal is None:
            if self.state == RETREAT:
                return (0, 0) # Đã núp, chờ hết giờ
            self.goal = self.pick_goal(world)
        tolerance = WAYPOINT_DISTANCE if self.state == RETREAT else ARRIVE_DISTANCE
        move = self.navigate(self.goal, world, tolerance)
        if move is None: # Đã tới nơi
            self.goal = None
            if self.state == SEARCH and self.search_until is None:
                self.search_until = world.now + SEARCH_DURATION
            return (0, 0)
        return move

    def go_to_firing_spot(self, world):
        if world.now >= self.next_spot_time:
            self.next_spot_time = world.now + PATH_INTERVAL
            self.firing_spot = self.find_firing_spot(world)
        goal = self.firing_spot or (world.player.x, world.player.y)
        return self.navigate(goal, world, SPOT_DISTANCE) or (0, 0)

    def find_firing_spot(self, world):
        """Ô gần nhất mà đứng đó bắn tới được người chơi và hiện trọn trên màn hình của họ.

        Xe to không vào được khe hẹp như người chơi. Đi tới ô gần họ nhất thì có thể kẹt sau góc tường.
        """
        tank, player, grid = self.tank, world.player, self.grid(world)
        reach = tank.KEEP_DISTANCE[1]

        def is_good(spot, margin):
            if math.dist(spot, (player.x, player.y)) > reach:
                return False
            body = pygame.Rect(0, 0, tank.size, tank.size)
            body.center = spot
            angle = math.atan2(player.y - spot[1], player.x - spot[0])
            return (world.view.contains(body.inflate(2 * margin, 2 * margin))
                    and is_path_clear(spot, player, angle, world.walls, margin))

        spots = sorted(map(grid.center, grid.free_list), key=self.distance_to)
        # Chừa dư vài pixel vì xe không bao giờ dừng đúng tâm ô. Chỗ quá hẹp thì đành chọn sát sao
        for margin in (2 * SPOT_DISTANCE, 0):
            if self.firing_spot and is_good(self.firing_spot, margin):
                return self.firing_spot # Không đổi ý giữa đường khi chỗ cũ vẫn dùng được
            for spot in spots:
                if is_good(spot, margin):
                    return spot
        return None

    def distance_to(self, point):
        return math.dist((self.tank.x, self.tank.y), point)

    def pick_goal(self, world):
        grid = self.grid(world)
        if self.state == SEARCH:
            nearby = grid.points_within(self.search_center, SEARCH_RADIUS)
            if nearby:
                return self.rng.choice(nearby)
        return grid.random_point(self.rng)

    def navigate(self, goal, world, tolerance=ARRIVE_DISTANCE):
        """Hướng đi tới goal, vòng qua tường nếu cần. None khi đã tới chỗ gần nhất có thể."""
        grid = self.grid(world)
        position = (self.tank.x, self.tank.y)
        if not grid.is_free(*goal):
            goal = grid.center(grid.nearest_cell(goal))
        if self.is_at(goal, tolerance):
            return None
        if grid.is_line_clear(position, goal):
            # Vẫn ghi vào path: khung hình sau đường thẳng có thể bị coi là vướng do làm tròn
            self.path = [goal]
            self.path_goal = goal
            return self.direction_to(goal)

        goal_moved = self.path_goal is None or math.dist(self.path_goal, goal) > GRID_SIZE
        if (goal_moved or not self.path) and world.now >= self.next_path_time:
            self.next_path_time = world.now + PATH_INTERVAL
            self.path = grid.find_path(position, goal)
            self.path_goal = goal
            if self.path is None:
                self.path = []
                return None

        while self.path and self.is_at(self.path[0], WAYPOINT_DISTANCE):
            self.path.pop(0)
        while len(self.path) > 1 and grid.is_line_clear(position, self.path[1]):
            self.path.pop(0)
        return self.direction_to(self.path[0]) if self.path else (0, 0)

    def strafe(self, world):
        """Đi ngang quanh người chơi, đồng thời giữ khoảng cách ưa thích của loại xe này."""
        if self.tank.locked_angle is not None:
            return (0, 0) # Đang ngắm bằng tia laser thì đứng yên
        if world.now < self.hold_until:
            return (0, 0)
        if world.now >= self.next_strafe_flip:
            self.next_strafe_flip = world.now + self.rng.uniform(1200, 2500)
            self.strafe_side = -self.strafe_side

        distance = math.hypot(world.player.x - self.tank.x, world.player.y - self.tank.y)
        nearest, farthest = self.tank.KEEP_DISTANCE
        radial = 1 if distance > farthest else -1 if distance < nearest else 0
        to_x, to_y = self.direction_to((world.player.x, world.player.y))
        side = self.strafe_side
        options = [(radial, side), (radial, -side), (radial, 0), (0, side), (0, -side)]
        for forward, sideways in options:
            x, y = to_x * forward - to_y * sideways, to_y * forward + to_x * sideways
            length = math.hypot(x, y)
            if length and self.can_step(x / length, y / length, world):
                if sideways == -side:
                    if world.now - self.last_blocked < BOXED_IN_TIME:
                        # Vừa đổi hướng xong lại vướng: khe quá hẹp, đi nữa chỉ rung tại chỗ
                        self.hold_until = world.now + HOLD_TIME
                        return (0, 0)
                    self.last_blocked = world.now
                    self.strafe_side = sideways
                return (x / length, y / length)
        return (0, 0)

    def can_step(self, x, y, world):
        grid = self.grid(world)
        start = (self.tank.x, self.tank.y)
        end = (start[0] + x * LOOK_AHEAD, start[1] + y * LOOK_AHEAD)
        return grid.is_free(*end) and grid.is_line_clear(start, end)

    def watch_for_stuck(self, move, world):
        """Muốn đi mà đứng yên quá lâu: tính lại đường và lách sang một ô bên cạnh."""
        position = (self.tank.x, self.tank.y)
        if move == (0, 0) or math.dist(position, self.anchor) > ARRIVE_DISTANCE:
            self.anchor = position
            self.anchor_time = world.now
        elif world.now - self.anchor_time > STUCK_TIME:
            self.anchor_time = world.now
            self.path = []
            self.path_goal = None
            grid = self.grid(world)
            # Chỉ chọn chỗ đi thẳng tới được, không thì lại húc vào chính góc tường đang vướng
            nearby = [point for point in grid.points_within(position, 3 * GRID_SIZE) if grid.can_walk(position, point)]
            if nearby:
                self.detour = self.rng.choice(nearby)
                self.detour_until = world.now + STUCK_TIME

    def is_at(self, point, tolerance=ARRIVE_DISTANCE):
        return math.dist((self.tank.x, self.tank.y), point) <= tolerance

    def direction_to(self, point):
        dx, dy = point[0] - self.tank.x, point[1] - self.tank.y
        length = math.hypot(dx, dy)
        return (dx / length, dy / length) if length else (1.0, 0.0)

    # --- Ngắm và bắn ---
    def roll_aim_error(self):
        return math.radians(self.rng.uniform(-self.max_aim_error, self.max_aim_error))

    def choose_aim(self, move, world):
        """Trả về (góc nòng súng, có bắn không). Nòng xoay dần chứ không quay ngay lập tức."""
        tank, player = self.tank, world.player
        if tank.locked_angle is not None and tank.HUNTS:
            # Đòn của boss đã báo trước thì ra tới cùng, trừ khi nó không còn trên màn hình
            return tank.locked_angle, world.view.contains(tank.get_rect().inflate(-20, -20))
        if tank.locked_angle is not None:
            # Đã khóa hướng bắn: giữ lệnh bắn, chỉ hủy khi mất dấu hoặc vướng tường
            return tank.locked_angle, self.state == ATTACK and is_shot_clear(tank, player, tank.locked_angle, world.walls)
        if tank.last_shot_time != self.aimed_shot:
            self.aimed_shot = tank.last_shot_time
            self.aim_error = self.roll_aim_error()

        if self.sees_player:
            target = aim_at(tank, player)[0] + self.aim_error
        elif move != (0, 0):
            target = math.atan2(move[1], move[0])
        else:
            target = tank.angle_rad
        aim = math.radians(turn_towards(math.degrees(tank.angle_rad), math.degrees(target), ENEMY_TURRET_TURN_SPEED))

        aligned = math.cos(aim - target) > 0.9999
        if (self.state != ATTACK or tank.RAMS or not aligned
                or world.now - self.seen_since < self.reaction):
            return aim, False
        if not is_shot_clear(tank, player, aim, world.walls):
            self.aim_error = self.roll_aim_error() # Độ lệch này làm đạn quẹt tường, ngắm lại
            return aim, False
        return aim, True
