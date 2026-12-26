"""Lệnh điều khiển một chiếc tank trong một khung hình.

Bàn phím, AI (và sau này là mạng) đều chỉ tạo ra Command; tank không cần biết
lệnh đến từ đâu. Chỉ chứa số và chuỗi để có thể gửi đi được.
"""
from dataclasses import dataclass
from typing import Optional

DASH = "dash"
SHIELD = "shield"
SPREAD = "spread"
HOMING = "homing"
BOOST = "boost"


@dataclass(frozen=True)
class Command:
    move_x: float = 0.0             # Hướng đi, độ dài tối đa là 1 (hết tốc lực)
    move_y: float = 0.0
    aim: Optional[float] = None     # Góc nòng súng (radian), None = giữ nguyên
    aim_distance: Optional[float] = None # Khoảng cách tới điểm ngắm, đạn không xuất hiện xa hơn điểm này
    fire: bool = False
    skills: frozenset = frozenset() # Kỹ năng vừa bấm, hoặc phím giữ của các kỹ năng tự lặp lại
    held: frozenset = frozenset()   # Kỹ năng mà phím của nó còn đang giữ, cho phát bắn tích lực
