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
# HÌNH ẢNH (không ảnh hưởng lối chơi)
# ==========================================
SHADOW_ALPHA = 125              # Độ đậm của bóng đổ
WALL_SHADOW_OFFSET = (9, 11)    # Ánh sáng từ trên trái nên mọi bóng lệch xuống phải
TANK_SHADOW_OFFSET = (7, 9)
TURRET_SHADOW_OFFSET = (4, 5)
BUSH_FADED_ALPHA = 85           # Bụi cỏ mờ tới mức này khi có xe nhìn thấy được ở trong
BUSH_FADE_SPEED = 20
CONCEALED_PLAYER_ALPHA = 215    # Xe người chơi trong suốt chừng này khi đang tàng hình
CAMERA_MARGIN_X = 60            # Camera nhìn quá mép map chừng này, để xe ở sát mép không bị HUD che
CAMERA_MARGIN_TOP = 75
CAMERA_MARGIN_BOTTOM = 145
BORDER_SIZE = 170               # Bề dày rừng cây quanh map, phải lớn hơn lề camera cộng độ rung
VIGNETTE_ALPHA = 120            # Độ tối ở bốn góc màn hình

EXPLOSION_SIZE = 170
MAX_PARTICLES = 250             # Tổng số hạt (khói, mảnh vỡ, tia lửa) cùng lúc
MAX_SCORCHES = 16               # Số vết cháy xém trên đất
SCORCH_DURATION = 12000
RECOIL_DISTANCE = 7             # Nòng giật lùi tối đa khi bắn
SHIELD_RADIUS = 62
PLAYER_RING_RADIUS = 53         # Vòng sáng mảnh dưới xe người chơi
SCREEN_SHAKE = True             # Đặt False để tắt rung màn hình
SHAKE_EXPLOSION = 5             # Biên độ rung (pixel)
SHAKE_DAMAGE = 4
SHAKE_BOSS_INTRO = 2
SHAKE_BOSS_DEATH = 12
BIG_EXPLOSION_SIZE = 330
POPUP_TIME = 850                # Số sát thương và chữ nhặt đồ bay lên trong bao lâu
MAX_POPUPS = 40
SPAWN_FADE_TIME = 500           # Địch mới xuất hiện sẽ hiện dần (chỉ là hình ảnh)
HURT_FLASH_TIME = 450           # Viền màn hình chớp đỏ khi trúng đạn
LOW_HP_RATIO = 0.3              # Dưới mức này viền đỏ nhịp nhẹ và thanh máu nhấp nháy

MAX_ENEMY_ARROWS = 3            # Số mũi tên chỉ địch ngoài màn hình
HUD_FADED_ALPHA = 102           # Khung HUD còn 40% khi có xe ở dưới
HUD_FADE_SPEED = 20
BAR_WIDTH_RATIO = 0.72          # Chiều dài thanh máu so với size xe
BAR_HEIGHT = 7
HP_BAR_OFFSET = 18              # Thanh máu nằm trên mép xe chừng này
MP_BAR_OFFSET = 9
ITEM_BOB_HEIGHT = 3             # Vật phẩm nhấp nhô lên xuống chừng này
ITEM_BLINK_TIME = 3000          # Nhấp nháy trong khoảng này trước khi biến mất
END_SCREEN_DELAY = 700          # Hết trận chờ bấy lâu mới hiện bảng: kịp thấy vụ nổ, không bấm nhầm khi đang bắn
ENERGY_WARNING_TIME = 900       # Dòng "Không đủ năng lượng" hiện bao lâu

# ==========================================
# ÂM THANH
# ==========================================
DEFAULT_MUSIC_VOLUME = 0.5
DEFAULT_EFFECTS_VOLUME = 0.8
AUDIO_BUFFER = 512              # Số mẫu trong bộ đệm: nhỏ thì tiếng ra ngay (khoảng 12 ms), nhỏ quá thì rè
FULL_VOLUME_RANGE = 200         # Trong khoảng này nghe to hết cỡ
HEARING_RANGE = 1300            # Xa hơn thì không nghe thấy
PAN_RANGE = 600                 # Lệch ngang chừng này thì nghe rõ một bên
MAX_PAN = 0.75                  # Bên kia vẫn nghe được một chút
MUSIC_FADE_TIME = 1200          # Chuyển bài mờ dần trong bao lâu
PAUSED_MUSIC_VOLUME = 0.35      # Nhạc nhỏ lại khi tạm dừng
KAMIKAZE_BEEP_RANGE = 480       # Kamikaze gần hơn mức này thì bíp, càng gần càng dồn
HEARTBEAT_INTERVAL = 950

# ==========================================
# CÂN BẰNG GAME (thời gian: mili giây, tốc độ: pixel/khung hình)
# ==========================================

# --- Người chơi ---
PLAYER_SPEED = 2
PLAYER_SIZE = 80
PLAYER_TURRET_ZOOM = 1.12       # Cạnh ảnh tháp pháo so với size xe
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

# --- Tháp pháo, đo trên ảnh gốc 256x256 ---
SPRITE_SIZE = 256
TURRET_PIVOT = (97, 128)        # Trục xoay
TURRET_BARREL = SPRITE_SIZE - TURRET_PIVOT[0] # Từ trục tới đầu nòng (mép phải ảnh)
# Lỗ tròn đặt tháp pháo nằm lùi sau tâm thân xe bao nhiêu so với size
WIDE_BODY_MOUNT = 46 / SPRITE_SIZE   # Thân xe người chơi và bắn tỉa
ENEMY_BODY_MOUNT = 38 / SPRITE_SIZE

# --- Đạn ---
BULLET_LENGTH = 36              # Chiều dài hình vẽ, không ảnh hưởng va chạm
HOMING_BULLET_LENGTH = 40
SNIPER_BULLET_LENGTH = 64
ENEMY_BULLET_SIZE = (40, 24)
BULLET_RADIUS = 20
BULLET_SPEED = 7                # Tốc độ rời nòng của đạn thường và đạn đuổi
HOMING_BULLET_SPEED = 5         # Tốc độ khi đạn đuổi đã khóa mục tiêu
HOMING_TURN_SPEED = 0.08        # Radian mỗi khung hình
HOMING_RANGE = 400

# --- Kẻ địch ---
MAX_SNIPERS = 2                 # Số xe bắn tỉa tối đa cùng lúc
ENEMY_SPAWN_INTERVAL = 2000     # Chờ bấy lâu mới ra địch đầu tiên của ván
WAVE_SPAWN_INTERVAL = 600       # Hai địch trong một đợt ra cách nhau chừng này
MIN_SPAWN_DISTANCE = 500        # Địch sinh ra cách người chơi ít nhất chừng này
SCORE_PER_KILL = 10
ENEMY_SPACING = 0.8             # Khoảng cách tối thiểu giữa hai xe địch, theo size trung bình
ENEMY_PUSH_SPEED = 0.7          # Lực đẩy tối đa mỗi khung hình khi hai xe đè lên nhau

ENEMY_SPEED = 1.4
ENEMY_SIZE = 100
ENEMY_TURRET_ZOOM = 1.12
ENEMY_TURRET_TURN_SPEED = 10    # Số độ nòng súng của bot xoay được mỗi khung hình
ENEMY_MAX_HP = 40               # Trúng 2 viên còn 25% (đủ để RETREAT), viên thứ 3 thì chết
ENEMY_BULLET_DAMAGE = 12
ENEMY_SIGHT_RANGE = 750
ENEMY_ATTACK_RANGE = 350
ENEMY_KEEP_DISTANCE = (180, 300) # Khoảng cách (gần nhất, xa nhất) muốn giữ khi đánh

SNIPER_SIZE = 80
SNIPER_TURRET_ZOOM = 1.3
SNIPER_MAX_HP = 40
SNIPER_BULLET_DAMAGE = 15
SNIPER_BULLET_SPEED = 10
SNIPER_AIM_TIME = 800           # Tia ngắm hiện bấy lâu trước khi bắn
SNIPER_LASER_LENGTH = 1000
SNIPER_SIGHT_RANGE = 700
SNIPER_ATTACK_RANGE = 470       # Còn phải nằm trọn trong khung nhìn mới được khóa mục tiêu
SNIPER_KEEP_DISTANCE = (260, 330) # Phải nhỏ hơn nửa chiều cao màn hình trừ nửa thân xe (344)

KAMIKAZE_SIZE = 100
KAMIKAZE_SPEED = 2.6            # Nhanh hơn người chơi: phải bắn hạ hoặc lướt để né
KAMIKAZE_MAX_HP = 30
KAMIKAZE_DAMAGE = 30
KAMIKAZE_BOOST_SPEED = 3.2
KAMIKAZE_BOOST_RANGE = 250      # Bắt đầu lao vào khi còn dưới khoảng này

# --- Boss ---
BOSS_NAME = "TRÙM THIẾT GIÁP"
BOSS_SIZE = 160
BOSS_SPEED = 0.9
BOSS_MAX_HP = 900
BOSS_SCORE = 100
BOSS_ATTACK_RANGE = 450         # Còn phải nằm trọn trong khung nhìn mới được ra đòn
BOSS_KEEP_DISTANCE = (0, 300)   # Không bao giờ lùi; đứng chỗ nào trong tầm này cũng bắn tới được
BOSS_SPAWN_RANGE = 900          # Không ra quá xa để người chơi kịp thấy màn ra mắt
BOSS_INTRO_TIME = 1500          # Màn ra mắt: chưa đi, chưa bắn
BOSS_WINDUP = 800               # Vùng đỏ trên đất hiện bấy lâu trước khi bắn
BOSS_ATTACK_DELAY = 1400        # Cộng với shoot_cooldown của độ khó thành khoảng cách giữa hai đòn
BOSS_FAN_COUNT = 5              # Chùm hình quạt
BOSS_RING_COUNT = 12            # Vòng quanh thân, cách đều 30 độ
BOSS_FAN_STEP = 24              # Góc giữa hai viên của chùm. Từ 24 độ thì xe 80px lách qua được ở 300px
BOSS_MUZZLE = 60                # Đạn xuất hiện cách tâm boss chừng này
BOSS_BULLET_DAMAGE = 10
BOSS_RAGE_HP_RATIO = 0.5        # Dưới mức này: ra đòn nhanh hơn, gọi Kamikaze, bốc khói
BOSS_RAGE_SPEEDUP = 0.7         # Khoảng cách giữa hai đòn còn chừng này
BOSS_SUMMONS = 2                # Số Kamikaze gọi thêm, chỉ một lần
BOSS_DEATH_TIME = 2000          # Nổ nhiều đợt bấy lâu rồi mới CHIẾN THẮNG

# --- AI ---
BUSH_SPOT_RANGE = 120           # Bot ở gần hơn mức này thì thấy cả người chơi trong bụi
SEARCH_DURATION = 4000          # Thời gian tìm quanh vị trí thấy lần cuối
SEARCH_RADIUS = 200
HIT_SEARCH_DISTANCE = 400       # Bị bắn lén: đi tìm ngược hướng đạn chừng này
RETREAT_HP_RATIO = 0.3
RETREAT_DURATION = 4000
RETREAT_RANGE = 200             # Chỉ rút tới chỗ khuất trong quãng đường này
PATH_INTERVAL = 500             # Mỗi bot tính lại đường không dày hơn mức này
STUCK_TIME = 1000               # Muốn đi mà đứng yên quá mức này thì tìm lối khác

# --- Các đợt địch: loại -> số lượng. Thứ tự ra trong một đợt là ngẫu nhiên ---
WAVES = (
    {"tank": 6},
    {"tank": 5, "kamikaze": 3},
    {"tank": 5, "kamikaze": 2, "sniper": 3},
    {"tank": 6, "kamikaze": 3, "sniper": 3},
    {"tank": 6, "kamikaze": 4, "sniper": 3, "boss": 1}, # Boss luôn ra sau cùng, khi đã hạ hết xe khác
)
TOTAL_ENEMIES = sum(sum(wave.values()) for wave in WAVES)
WAVE_BREAK = 5000               # Nghỉ giữa hai đợt
WAVE_HEAL = 25                  # Máu hồi khi xong một đợt, năng lượng thì hồi đầy

# reaction: từ lúc thấy đến lúc được bắn (ms); aim_error: độ lệch tối đa (độ);
# shoot_cooldown: thời gian giữa hai phát bắn (ms); damage: hệ số nhân mọi sát thương của địch;
# max_enemies: số địch tối đa trên map cùng lúc
DIFFICULTIES = {
    "Dễ": {"reaction": 700, "aim_error": 12, "shoot_cooldown": 2400, "damage": 0.6, "max_enemies": 5},
    "Vừa": {"reaction": 350, "aim_error": 7, "shoot_cooldown": 1500, "damage": 1.0, "max_enemies": 6},
    "Khó": {"reaction": 200, "aim_error": 4, "shoot_cooldown": 1000, "damage": 1.2, "max_enemies": 8},
}
DEFAULT_DIFFICULTY = "Vừa"

# --- Vật phẩm ---
ITEM_DROP_CHANCE = 0.12
ITEM_LIFESPAN = 10000
ITEM_HP_RESTORE = 50
ITEM_MP_RESTORE = 50
