"""Các đợt địch của một ván: đang ở đợt mấy, còn những loại nào chưa ra, đang nghỉ hay đang đánh.

Chỉ giữ trạng thái. Thời gian đều truyền từ game_clock vào nên tạm dừng là đứng yên. Thành phần
từng đợt khai báo ở WAVES trong settings.py.
"""
import math
from settings import *


class Waves:
    def __init__(self, rng):
        self.rng = rng
        self.break_started = 0
        self.break_until = ENEMY_SPAWN_INTERVAL # Trước đợt 1 chỉ chờ ngắn
        self.start(1)

    def start(self, number):
        self.number = number            # Đếm từ 1
        self.queue = [kind for kind, count in WAVES[number - 1].items() for _ in range(count)]
        self.rng.shuffle(self.queue)
        self.total = len(self.queue)
        self.killed = 0                 # Đã hạ trong đợt này

    def start_next(self, now):
        """Sang đợt sau, bắt đầu bằng một khoảng nghỉ."""
        self.start(self.number + 1)
        self.break_started = now
        self.break_until = now + WAVE_BREAK

    @property
    def is_last(self):
        return self.number == len(WAVES)

    def is_break(self, now):
        return now < self.break_until

    def get_countdown(self, now):
        """Số giây còn lại của khoảng nghỉ, làm tròn lên."""
        return max(0, math.ceil((self.break_until - now) / 1000))

    def take_next(self, enemies, max_enemies):
        """Lấy loại địch tiếp theo ra khỏi hàng chờ, None nếu chưa được phép thêm."""
        if len(enemies) >= max_enemies:
            return None
        snipers = sum(enemy.KIND == "sniper" for enemy in enemies)
        for i, kind in enumerate(self.queue):
            if kind == "sniper" and snipers >= MAX_SNIPERS: # Đủ bắn tỉa thì loại khác ra trước
                continue
            if kind == "boss" and (enemies or len(self.queue) > 1): # Boss chờ mọi xe khác bị hạ
                continue
            return self.queue.pop(i)
        return None

    def get_remaining(self):
        """Số địch của đợt này còn phải hạ, tính cả những xe chưa ra."""
        return max(0, self.total - self.killed)

    def is_cleared(self, enemies):
        return not self.queue and not enemies
