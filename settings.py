# Cài đặt màn hình (Kích thước cửa sổ hiển thị to hơn)
WIDTH = 1024
HEIGHT = 768

# Kích thước toàn bộ thế giới game (Bản đồ rộng hơn rất nhiều)
MAP_WIDTH = 2400
MAP_HEIGHT = 1800

FPS = 60
GRID_SIZE = 40 # Cạnh một ô trên lưới tìm đường
MAX_FRAME_TIME = 100 # Mili giây tối đa đồng hồ game được tăng trong một khung hình

# Định nghĩa màu sắc (RGB)
BG_COLOR = (200, 220, 255)
BLACK = (0, 0, 0)
WHITE = (255, 255, 255) # --- ĐÂY CHÍNH LÀ DÒNG CHÚNG TA VỪA THÊM ---
GREEN = (34, 139, 34)
RED = (255, 0, 0)
YELLOW = (255, 255, 0)
BLUE = (0, 0, 255)
GRAY = (128, 128, 128)

# ==========================================
# CÂN BẰNG GAME (thời gian: mili giây, tốc độ: pixel/khung hình)
# ==========================================

# --- Người chơi ---
PLAYER_SPEED = 2
PLAYER_SIZE = 80
PLAYER_TURRET_LENGTH = 1.25     # Chiều dài ảnh nòng súng so với thân xe
PLAYER_MAX_HP = 100
PLAYER_MAX_MP = 100
PLAYER_MP_REGEN = 0.1           # MP hồi mỗi khung hình
PLAYER_BULLET_DAMAGE = 15
NORMAL_SHOOT_COOLDOWN = 300
REVEAL_DURATION = 1000          # Bắn trong bụi cỏ sẽ lộ vị trí trong khoảng này
INVINCIBLE_DURATION = 5000

DASH_SPEED_MULTIPLIER = 2.5
DASH_DURATION = 300
DASH_COOLDOWN = 2000
DASH_COST = 20

SHIELD_DURATION = 2000
SHIELD_COOLDOWN = 5000
SHIELD_COST = 40

SPREAD_ANGLE_DEG = 15
SPREAD_COOLDOWN = 2000
SPREAD_COST = 30

HOMING_COOLDOWN = 1000
HOMING_COST = 15

# --- Thân xe (người chơi và địch) ---
BODY_TURN_SPEED = 8             # Số độ thân xe xoay được tối đa mỗi khung hình

# --- Đạn ---
BULLET_RADIUS = 20
BULLET_SPEED = 7                # Tốc độ rời nòng của mọi loại đạn
HOMING_BULLET_SPEED = 5         # Tốc độ khi đạn đuổi đã khóa mục tiêu
HOMING_TURN_SPEED = 0.08        # Radian mỗi khung hình
HOMING_RANGE = 400

# --- Kẻ địch ---
TOTAL_ENEMIES = 50
MAX_ENEMIES_ON_MAP = 8
ENEMY_SPAWN_INTERVAL = 2000
MIN_SPAWN_DISTANCE = 500        # Địch sinh ra cách người chơi ít nhất chừng này
SCORE_PER_KILL = 10
ENEMY_SPACING = 0.8             # Khoảng cách tối thiểu giữa hai xe địch, theo size trung bình
ENEMY_PUSH_SPEED = 0.7          # Lực đẩy tối đa mỗi khung hình khi hai xe đè lên nhau

ENEMY_SPEED = 1.0
ENEMY_SIZE = 100
ENEMY_TURRET_LENGTH = 1.2
ENEMY_MAX_HP = 30
ENEMY_SHOOT_COOLDOWN = 2000
ENEMY_BULLET_DAMAGE = 10

SNIPER_SIZE = 80
SNIPER_TURRET_LENGTH = 1.5
SNIPER_STOP_DISTANCE = 500      # Bắn tỉa dừng lại khi cách người chơi dưới mức này
SNIPER_BULLET_DAMAGE = 20

KAMIKAZE_SIZE = 100
KAMIKAZE_SPEED = 2.6            # Nhanh hơn người chơi: phải bắn hạ hoặc lướt để né
KAMIKAZE_DAMAGE = 30

# --- Vật phẩm ---
ITEM_DROP_CHANCE = 0.3
ITEM_LIFESPAN = 10000
ITEM_HP_RESTORE = 50
ITEM_MP_RESTORE = 50
