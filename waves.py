"""Các đợt địch của một ván: đang ở đợt mấy, còn những loại nào chưa ra, đang nghỉ hay đang đánh.

Chỉ giữ trạng thái. Thời gian đều truyền từ game_clock vào nên tạm dừng là đứng yên. Thành phần
từng đợt khai báo ở WAVES trong settings.py; chế độ vô tận tính bằng công thức từ các số ENDLESS_ cũng ở đó.
"""
import math
from dataclasses import dataclass
from settings import *


@dataclass(frozen=True)
class Strength:
    """Địch của một đợt mạnh hơn bình thường bao nhiêu. Mọi số đều là hệ số nhân, trừ hai mục cuối."""
    hp: float = 1
    damage: float = 1
    pace: float = 1                             # Khoảng nghỉ giữa hai phát bắn, càng nhỏ bắn càng nhanh
    boss_hp: float = 1
    extra_enemies: int = 0                      # Số địch cùng lúc được thêm so với độ khó
    boss_calls: tuple = (BOSS_RAGE_HP_RATIO,)   # Boss gọi Kamikaze mỗi khi máu tụt dưới một mốc


NORMAL_STRENGTH = Strength()


class Waves:
    """Chế độ thường: đúng các đợt trong WAVES rồi thắng."""
    BREAK = WAVE_BREAK
    HAS_UPGRADES = False

    def __init__(self, rng):
        self.rng = rng
        self.break_started = 0
        self.break_until = ENEMY_SPAWN_INTERVAL # Trước đợt 1 chỉ chờ ngắn
        self.start(1)

    def start(self, number):
        self.number = number            # Đếm từ 1
        self.strength = self.get_strength(number)
        self.queue = [kind for kind, count in self.get_counts(number).items() for _ in range(count)]
        self.rng.shuffle(self.queue)
        self.total = len(self.queue)
        self.killed = 0                 # Đã hạ trong đợt này

    def get_counts(self, number):
        return WAVES[number - 1]

    def get_strength(self, number):
        return NORMAL_STRENGTH

    def get_max_enemies(self, base):
        """Số địch cùng lúc trên map. base: mức của độ khó."""
        return base

    def get_heal(self, player):
        """Máu hồi khi xong một đợt."""
        return WAVE_HEAL

    def get_label(self):
        """Đang ở đợt mấy, để hiện lên màn hình."""
        return f"{self.number}/{len(WAVES)}"

    def start_next(self, now):
        """Sang đợt sau, bắt đầu bằng một khoảng nghỉ."""
        self.start(self.number + 1)
        self.break_started = now
        self.break_until = now + self.BREAK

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


class EndlessWaves(Waves):
    """Chế độ vô tận: không có đợt cuối, địch đông và mạnh dần."""
    BREAK = ENDLESS_SPAWN_DELAY # Trước đó người chơi đã chọn nâng cấp và chờ đếm 3-2-1
    HAS_UPGRADES = True
    is_last = False

    def get_counts(self, number):
        return get_endless_counts(number)

    def get_strength(self, number):
        return get_endless_strength(number)

    def get_max_enemies(self, base):
        return min(ENDLESS_MAX_ENEMIES, base + self.strength.extra_enemies)

    def get_heal(self, player):
        return round(ENDLESS_WAVE_HEAL * player.kind.hp) + player.get_bonus("heal")

    def get_label(self):
        return str(self.number)


def get_endless_counts(number):
    """Loại địch -> số lượng ở đợt number."""
    base, step, most = ENDLESS_COUNT
    has_boss = number % ENDLESS_BOSS_EVERY == 0
    total = round(min(most, base + step * number) * (ENDLESS_BOSS_ESCORT if has_boss else 1))
    counts = {kind: round(total * share) for kind, (first, share) in ENDLESS_SHARES.items() if number >= first}
    counts = {"tank": total - sum(counts.values()), **counts}
    if has_boss:
        counts["boss"] = 1
    return counts


def get_endless_strength(number):
    def grow(growth):
        first, a, b = growth
        later = max(0, number - first)
        return 1 + a * later + b * later ** 2

    boss = max(1, number // ENDLESS_BOSS_EVERY)
    pace, fastest = ENDLESS_FIRE_PACE
    return Strength(hp=grow(ENDLESS_HP_GROWTH), damage=grow(ENDLESS_DAMAGE_GROWTH), pace=max(fastest, pace ** (number - 1)),
                    boss_hp=ENDLESS_BOSS_HP_GROWTH ** (boss - 1), extra_enemies=(number - 1) // ENDLESS_MORE_ENEMIES,
                    boss_calls=(BOSS_RAGE_HP_RATIO, ENDLESS_SECOND_CALL) if boss >= ENDLESS_TWO_CALLS_FROM else (BOSS_RAGE_HP_RATIO,))
