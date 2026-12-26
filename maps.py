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
    bush_ramp: tuple = None
    ground_image: str = "ground_tile.png"
    ground_ramp: tuple = None
    patches: tuple = ((28, 62, 14, 60), (150, 170, 60, 36), (44, 84, 20, 54))   # Mảng màu lớn đậm nhạt trên nền
    dirt: tuple = ((112, 84, 46, 150), (134, 104, 62, 130))                     # Mảng đất: (vòng ngoài, vòng trong)
    pebble_edge: tuple = (48, 62, 24)
    decor: str = "flowers"          # Thứ rải sau cùng trên nền: một tên trong DECORS của renderer.py
    decor_colors: tuple = ((240, 240, 232), (244, 214, 92), (206, 160, 222))
    border: str = "trees"           # Viền ngoài: một tên trong BORDERS của renderer.py
    border_ramp: tuple = None       # Màu của đá làm viền
    outside: tuple = (16, 28, 10)   # Màu ở tận ngoài cùng, sau lớp viền
    bullet_shade: int = 0           # Độ đậm của quầng tối dưới mọi viên đạn, cho nền gần màu đạn. 0 là không có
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

# Rộng thoáng: các cụm đá nhỏ đủ nấp một chiếc xe, ở đâu cũng nhìn được xa
DESERT = GameMap(
    id="desert", name="Sa Mạc", start=(1200, 960),
    walls=(
        (320, 280, 160, 80), (320, 360, 80, 80), (880, 240, 80, 160), (1440, 280, 160, 80), (1520, 360, 80, 80),
        (2000, 320, 80, 160), (560, 680, 160, 80), (1120, 600, 160, 80), (1680, 720, 80, 160), (1760, 800, 80, 80),
        (240, 960, 80, 160), (800, 1040, 80, 160), (1440, 1080, 160, 80), (2080, 1000, 80, 160), (440, 1400, 160, 80),
        (1040, 1360, 80, 160), (1120, 1360, 80, 80), (1680, 1400, 80, 160), (2040, 1440, 160, 80),
    ),
    bushes=((560, 360, 256, 256), (1780, 440, 256, 256), (1160, 1100, 200, 200), (420, 1040, 256, 256),
            (1760, 1120, 256, 256), (1240, 1440, 256, 256), (1080, 280, 200, 200)),
    wall_ramp=((44, 24, 18), (112, 62, 42), (158, 96, 64), (206, 146, 100)),
    bush_images=("bush1.png", "bush3.png"),
    bush_ramp=((34, 44, 18), (92, 104, 40), (146, 150, 66), (206, 200, 116)),
    ground_ramp=((130, 106, 66), (139, 114, 73), (160, 134, 90)),
    patches=((104, 78, 44, 50), (178, 148, 98, 38), (116, 88, 50, 46)),
    dirt=((104, 78, 48, 105), (118, 92, 56, 95)),
    pebble_edge=(86, 56, 34),
    decor="dunes", decor_colors=((178, 150, 104), (100, 78, 46)),
    border="rocks", border_ramp=((40, 22, 16), (104, 60, 42), (146, 90, 62), (184, 126, 88)),
    outside=(38, 22, 16),
    bullet_shade=200,
    minimap=((112, 90, 56, 225), (150, 156, 62, 255), (224, 172, 124, 255)),
)

# Các con phố rộng 240 đến 280 pixel có nhiều góc cua, một quảng trường ở giữa và khoảng trống ở phía đông
CITY = GameMap(
    id="city", name="Thành Phố Đổ Nát", start=(1200, 900),
    walls=(
        (200, 200, 720, 80), (1160, 200, 400, 80), (1800, 200, 400, 80), (200, 280, 80, 320), (1160, 280, 80, 320),
        (2120, 280, 80, 320), (520, 520, 400, 80), (1480, 520, 400, 80), (840, 600, 80, 360), (200, 880, 400, 80),
        (1480, 880, 80, 400), (1800, 880, 400, 80), (200, 1200, 400, 80), (840, 1200, 400, 80), (1800, 1200, 80, 320),
        (2120, 1200, 80, 400), (520, 1280, 80, 240), (840, 1280, 80, 320), (200, 1520, 400, 80), (1160, 1520, 720, 80),
    ),
    bushes=((300, 300, 200, 200), (960, 280, 200, 200), (1900, 300, 200, 200), (300, 640, 200, 200),
            (1900, 980, 200, 200), (300, 1300, 200, 200), (940, 1300, 200, 200), (1560, 1300, 200, 200)),
    wall_ramp=((34, 30, 32), (108, 62, 54), (150, 92, 78), (196, 150, 132)),
    ground_ramp=((103, 101, 87), (110, 108, 93), (121, 119, 104)),
    patches=((82, 82, 72, 46), (138, 134, 116, 34), (92, 86, 74, 42)),
    dirt=((80, 74, 62, 105), (92, 86, 74, 85)),
    pebble_edge=(64, 62, 54),
    decor="paving", decor_colors=((78, 77, 68), (136, 134, 119)),
    border="rubble", border_ramp=((26, 26, 30), (70, 70, 76), (108, 106, 108), (150, 146, 142)),
    outside=(20, 21, 24),
    bullet_shade=70,
    minimap=((80, 80, 70, 225), (98, 158, 62, 255), (206, 132, 112, 255)),
)

MAPS = {game_map.id: game_map for game_map in (MEADOW, DESERT, CITY)}
DEFAULT_MAP = MEADOW.id
