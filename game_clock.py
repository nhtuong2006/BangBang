"""Đồng hồ dùng chung cho gameplay: chỉ chạy khi ván đấu đang PLAYING."""


class GameClock:
    def __init__(self):
        self._now = 0

    def tick(self, dt):
        """Cộng thêm dt mili giây."""
        self._now += dt

    def get_ticks(self):
        return self._now

    def reset(self):
        self._now = 0


game_clock = GameClock()
