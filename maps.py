"""Dữ liệu của các map. Thêm map mới chỉ cần thêm một GameMap vào danh sách ở cuối file.

Mọi map rộng MAP_WIDTH x MAP_HEIGHT. Tường nên đặt trên bội số của 40 (cạnh ô lưới tìm đường). Boss cần lối đi rộng từ
200 pixel. tests/test_maps.py kiểm tra map nào cũng đi lại được và boss bắn tới được mọi chỗ.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class GameMap:
    id: str
    name: str
    start: tuple                    # Chỗ xuất phát của người chơi (tâm xe)
    walls: tuple                    # (x, y, rộng, cao)
    bushes: tuple                   # (x, y, rộng, cao). Lá chỉ chiếm nửa giữa của khung này
    bush_images: tuple = ("bush1.png", "bush2.png", "bush3.png")

    # --- Hình ảnh, không ảnh hưởng lối chơi. ramp: tô lại ảnh theo dải màu tối -> sáng, None là giữ màu gốc ---
    wall_image: str = "wall.png"
    wall_ramp: tuple = None
    ground_image: str = "ground_tile.png"
    ground_ramp: tuple = None
    patches: tuple = ((28, 62, 14, 60), (150, 170, 60, 36), (44, 84, 20, 54))   # Mảng màu lớn đậm nhạt trên nền
    dirt: tuple = ((112, 84, 46, 150), (134, 104, 62, 130))                     # Mảng đất: (vòng ngoài, vòng trong)
    pebble_edge: tuple = (48, 62, 24)
    flowers: tuple = ((240, 240, 232), (244, 214, 92), (206, 160, 222))
    border: str = "trees"           # Viền ngoài: một tên trong BORDERS của renderer.py
    outside: tuple = (16, 28, 10)   # Màu ở tận ngoài cùng, sau lớp viền
    minimap: tuple = ((52, 76, 34, 225), (98, 158, 62, 255), (176, 142, 104, 255)) # Bản đồ nhỏ: (nền, bụi cỏ, tường)


MEADOW = GameMap(
    id="meadow", name="Đồng Cỏ", start=(1000, 1000),
    walls=(
        (1000, 800, 400, 80), (1180, 600, 80, 400), (200, 200, 400, 80),
        (200, 200, 80, 300), (400, 500, 200, 80), (1800, 200, 400, 80),
        (2160, 200, 80, 300), (1600, 400, 80, 200), (200, 1200, 80, 400),
        (200, 1600, 400, 80), (600, 1300, 300, 80), (2000, 1200, 80, 400),
        (1800, 1600, 400, 80), (1500, 1400, 80, 200), (800, 300, 200, 80),
        (1400, 600, 80, 200), (800, 1100, 80, 200), (1400, 1000, 300, 80),
    ),
    bushes=((400, 300, 256, 256), (1600, 800, 256, 256), (800, 1400, 256, 256), (1800, 400, 200, 200), (1000, 300, 200, 200)),
)

MAPS = {game_map.id: game_map for game_map in (MEADOW,)}
DEFAULT_MAP = MEADOW.id
