"""AI của địch: nhìn thế giới và trả về Command. Không vẽ gì để dễ test."""
import math
from dataclasses import dataclass
from command import Command


@dataclass
class World:
    """Những gì một bot được phép biết trong một khung hình."""
    player: object
    walls: list
    now: float


class ChaseBrain:
    """Đi thẳng về phía người chơi, đụng tường hoặc mất dấu thì rẽ ngẫu nhiên."""

    def __init__(self, tank, rng):
        self.tank = tank
        self.rng = rng
        self.avoid_until = 0
        self.avoid_angle = 0
        self.last_position = None

    def think(self, world):
        tank, player = self.tank, world.player
        hidden = player.is_concealed()
        aim = math.atan2(player.y - tank.y, player.x - tank.x)
        distance = math.hypot(player.x - tank.x, player.y - tank.y)

        if world.now > self.avoid_until:
            if hidden:
                self.avoid(world.now + 2000)
            elif self.last_position == (tank.x, tank.y) and distance >= tank.STOP_DISTANCE:
                self.avoid(world.now + 1000)
        self.last_position = (tank.x, tank.y)

        if world.now <= self.avoid_until:
            move = (math.cos(self.avoid_angle), math.sin(self.avoid_angle))
        elif distance < tank.STOP_DISTANCE:
            move = (0, 0)
        else:
            move = (math.cos(aim), math.sin(aim))
        return Command(*move, aim=aim, aim_distance=distance, fire=not hidden)

    def avoid(self, until):
        self.avoid_until = until
        self.avoid_angle = self.rng.uniform(0, 2 * math.pi)
