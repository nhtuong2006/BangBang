"""Bước thời gian cố định: trận đấu luôn tiến từng bước đúng STEP mili giây, máy nhanh hay chậm cũng vậy.

Một khung hình có thể gồm 0, 1 hoặc nhiều bước. Nhờ đó tốc độ xe, đạn và năng lượng không phụ thuộc FPS.
"""
import math
from settings import MAX_CATCH_UP_STEPS, STEP


class FixedStep:
    """Cộng dồn thời gian thật rồi đổi ra số bước cần chạy."""

    def __init__(self):
        self.left_over = 0.0    # Phần chưa đủ một bước, để dành cho khung hình sau

    def advance(self, elapsed):
        """Vừa trôi qua elapsed mili giây: trả về số bước phải chạy."""
        self.left_over += elapsed
        steps = int((self.left_over + 1e-6) / STEP) # Bù sai số làm tròn, không thì 60 FPS đúng chuẩn lại hụt bước
        self.left_over = max(0.0, self.left_over - steps * STEP)
        # Máy quá yếu hoặc cửa sổ vừa bị kéo: bỏ phần dư, không thì càng bù càng chậm
        return min(steps, MAX_CATCH_UP_STEPS)

    def get_wait(self, spent):
        """Đã tốn spent mili giây từ lần advance gần nhất: nên nghỉ mấy mili giây thì tới bước kế tiếp."""
        return max(0, math.ceil(STEP - self.left_over - spent))


def handle_events(game, player_input, events):
    """Game nhận sự kiện trước, rồi tới PlayerInput với trạng thái mới nhất: bấm "Tiếp tục" không bắn ra viên đạn nào."""
    for event in events:
        game.handle_event(event)
        player_input.handle_event(event, game.game_state == "PLAYING")


def run_steps(game, player_input, stepper, elapsed):
    """Chạy các bước của một khung hình. Trả về số bước.

    get_command() chỉ trả các phím bấm một lần (Q, chuột phải, bắn) ở lần gọi đầu, và chỉ quên chúng khi được gọi.
    Vì vậy chúng luôn tính đúng ở bước đầu tiên, còn khung hình không có bước nào thì chúng chờ khung sau.
    """
    steps = stepper.advance(elapsed)
    for _ in range(steps):
        game.update(player_input.get_command(game.player, game.get_camera()), STEP)
    return steps
