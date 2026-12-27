VERSION = "1.2" # Tăng số này khi ra bản mới. Hiện ở góc menu và trong crash.log

# Cài đặt màn hình (Kích thước cửa sổ hiển thị to hơn)
WIDTH = 1024
HEIGHT = 768

# Kích thước toàn bộ thế giới game (Bản đồ rộng hơn rất nhiều)
MAP_WIDTH = 2400
MAP_HEIGHT = 1800

FPS = 60
GRID_SIZE = 40 # Cạnh một ô trên lưới tìm đường
STEP = 1000 / FPS # Mỗi bước tính toán của trận đấu dài đúng chừng này mili giây
MAX_CATCH_UP_STEPS = 5 # Một khung hình bù nhiều nhất mấy bước. Dưới 12 FPS thì game chậm lại thay vì treo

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
RESUME_COUNTDOWN = 3000         # Đếm ngược 3-2-1 khi chơi tiếp từ tạm dừng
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

# --- Kỹ năng của các tank mới (năng lượng và hồi chiêu nằm trong TANKS bên dưới) ---
RAM_DISTANCE = 150              # Húc: lao về phía con trỏ
RAM_DURATION = 400
RAM_DAMAGE = 30
RAM_REACH = 18                  # Trúng địch khi còn cách chừng này, để hạ Kamikaze trước khi nó chạm vào xe
RAM_KNOCKBACK = 120
ARMOR_DURATION = 4000
ARMOR_DAMAGE_FACTOR = 0.4       # Chỉ nhận chừng này sát thương khi bật giáp
BLAST_DAMAGE = 30
BLAST_RADIUS = 110              # Tính tới mép thân địch
REPAIR_AMOUNT = 20
REPAIR_DURATION = 4000
STEALTH_DURATION = 3000
STEALTH_ALPHA = 95
RAPID_DURATION = 4000
RAPID_COOLDOWN_FACTOR = 0.5
MINE_DAMAGE = 45
MINE_RADIUS = 90
MINE_TRIGGER = 22               # Địch tới gần hơn mức này (tính từ mép thân) thì nổ
MINE_ARM_TIME = 500
MINE_LIFESPAN = 20000
MAX_MINES = 3                   # Thả thêm thì quả cũ nhất biến mất
LEAP_DISTANCE = 140             # Bật lùi: ngược hướng con trỏ
LEAP_DURATION = 220
TRAP_RADIUS = 130
TRAP_SLOW = 0.5                 # Địch trong bẫy chậm đi chừng này
BOSS_MAX_SLOW = 0.3
TRAP_LIFESPAN = 7000
PIERCE_DAMAGE = 35
PIERCE_BULLET_SPEED = 13
CHARGE_TIME = 1000              # Giữ chừng này thì đầy
CHARGE_DAMAGE = (20, 70)        # (vừa bấm đã thả, giữ đầy)
CHARGE_BULLET_SPEED = 14
CHARGE_SPEED_FACTOR = 0.8       # Đi chậm lại trong lúc tích lực

# --- Các tank của người chơi. Thêm tank mới: thêm một mục, HUD và menu tự đọc theo ---
# cooldown: mili giây giữa hai phát; body: ảnh thân, tô lại theo ramp (tối -> sáng) và phóng theo zoom;
# level: một nhãn trong TANK_LEVELS; mount: lỗ đặt tháp pháo lùi sau tâm xe bao nhiêu so với size; plates: vẽ thêm giáp và mũi húc.
# Mỗi kỹ năng: slot là phím (SPACE, E, Q, RMB = chuột phải), skill là tên kỹ năng viết trong tank.py
DEFAULT_TANK = "balanced"
FIRST_TANK, FIRST_DIFFICULTY = "heavy", "Dễ" # Chọn sẵn cho người mở game lần đầu, chưa có file lưu
TANK_LEVELS = {"Dễ chơi": (112, 214, 124), "Trung bình": (255, 208, 92), "Khó": (255, 132, 112)} # Nhãn trên thẻ tank và màu
MENU_STATES = ("START_MENU", "TANK_SELECT") # Các màn hình trước khi vào trận
TANKS = {
    "balanced": {
        "name": "Cân Bằng", "level": "Trung bình", "description": "Không mạnh hẳn, không yếu hẳn: chỗ nào cũng xoay xở được.",
        "hp": PLAYER_MAX_HP, "speed": PLAYER_SPEED, "damage": PLAYER_BULLET_DAMAGE, "cooldown": NORMAL_SHOOT_COOLDOWN, "bullet_speed": BULLET_SPEED,
        "body": "player_body.png", "ramp": None, "zoom": 1.0, "mount": WIDE_BODY_MOUNT, "plates": False, "shot_sound": "shot_player",
        "skills": (
            {"slot": "SPACE", "skill": "dash", "label": "LƯỚT", "icon": "dash", "color": (255, 222, 84), "cost": DASH_COST, "cooldown": DASH_COOLDOWN,
             "text": "Tăng tốc trong chốc lát để né đạn."},
            {"slot": "E", "skill": "shield", "label": "KHIÊN", "icon": "shield", "color": (124, 212, 255), "cost": SHIELD_COST, "cooldown": SHIELD_COOLDOWN,
             "text": "Chặn mọi sát thương trong 2 giây."},
            {"slot": "Q", "skill": "spread", "label": "CHÙM", "icon": "spread", "color": (255, 164, 66), "cost": SPREAD_COST, "cooldown": SPREAD_COOLDOWN,
             "text": "Bắn 3 viên cùng lúc theo hình quạt."},
            {"slot": "RMB", "skill": "homing", "label": "ĐUỔI", "icon": "homing", "color": (255, 118, 206), "cost": HOMING_COST, "cooldown": HOMING_COOLDOWN,
             "text": "Viên đạn tự bẻ lái theo địch gần nhất."},
        ),
    },
    "heavy": {
        "name": "Thiết Giáp", "level": "Dễ chơi", "description": "Chậm mà lì. Lao thẳng vào giữa đám địch.",
        "hp": 140, "speed": 1.5, "damage": 22, "cooldown": 500, "bullet_speed": BULLET_SPEED,
        "body": "player_body.png", "ramp": ((30, 34, 40), (104, 114, 126), (188, 198, 206), (250, 252, 255)), "zoom": 1.06, "mount": WIDE_BODY_MOUNT, "plates": True, "shot_sound": "shot_heavy",
        "skills": (
            {"slot": "SPACE", "skill": "ram", "label": "HÚC", "icon": "ram", "color": (255, 200, 96), "cost": 25, "cooldown": 4000,
             "text": "Lao về phía con trỏ, gây sát thương và đẩy lùi địch."},
            {"slot": "E", "skill": "armor", "label": "GIÁP", "icon": "armor", "color": (200, 214, 226), "cost": 35, "cooldown": 9000,
             "text": f"Giảm {1 - ARMOR_DAMAGE_FACTOR:.0%} sát thương nhận vào trong {ARMOR_DURATION // 1000} giây."},
            {"slot": "Q", "skill": "blast", "label": "ĐẠN NỔ", "icon": "blast", "color": (255, 128, 64), "cost": 30, "cooldown": 3000,
             "text": "Viên đạn nổ lan, trúng cả đám địch đứng gần nhau."},
            {"slot": "RMB", "skill": "repair", "label": "SỬA", "icon": "repair", "color": (112, 226, 130), "cost": 40, "cooldown": 20000,
             "text": f"Hồi dần {REPAIR_AMOUNT} máu trong {REPAIR_DURATION // 1000} giây."},
        ),
    },
    "scout": {
        "name": "Tốc Chiến", "level": "Khó", "description": "Nhanh và bắn liên tục, nhưng rất mỏng.",
        "hp": 80, "speed": 2.6, "damage": 9, "cooldown": 170, "bullet_speed": BULLET_SPEED,
        "body": "kamikaze_body.png", "ramp": ((44, 16, 4), (184, 82, 12), (252, 164, 52), (255, 242, 208)), "zoom": 1.3, "mount": 24 / SPRITE_SIZE * 1.3, "plates": False, "shot_sound": "shot_light",
        "skills": (
            {"slot": "SPACE", "skill": "dash2", "label": "LƯỚT x2", "icon": "dash2", "color": (255, 222, 84), "cost": 15, "cooldown": 2200, "charges": 2,
             "text": "Trữ được 2 lần lướt, bấm liền nhau để lướt tiếp."},
            {"slot": "E", "skill": "stealth", "label": "ẨN THÂN", "icon": "stealth", "color": (170, 196, 255), "cost": 35, "cooldown": 9000,
             "text": f"Địch mất dấu bạn trong {STEALTH_DURATION // 1000} giây. Bắn là lộ ngay."},
            {"slot": "Q", "skill": "rapid", "label": "BẮN DỒN", "icon": "rapid", "color": (255, 150, 70), "cost": 35, "cooldown": 9000,
             "text": f"Tốc độ bắn gấp đôi trong {RAPID_DURATION // 1000} giây."},
            {"slot": "RMB", "skill": "mine", "label": "MÌN", "icon": "mine", "color": (255, 104, 92), "cost": 25, "cooldown": 3000,
             "text": f"Thả mìn dưới xe, địch tới gần thì nổ. Tối đa {MAX_MINES} quả."},
        ),
    },
    "marksman": {
        "name": "Xạ Thủ", "level": "Trung bình", "description": "Đạn nhanh và đau, đánh tốt nhất từ xa.",
        "hp": 100, "speed": 2.0, "damage": 20, "cooldown": 380, "bullet_speed": 11,
        "body": "enemy_body.png", "ramp": ((26, 12, 44), (98, 50, 158), (180, 128, 238), (246, 236, 255)), "zoom": 1.32, "mount": ENEMY_BODY_MOUNT * 1.32, "plates": False, "shot_sound": "shot_marksman",
        "skills": (
            {"slot": "SPACE", "skill": "leap", "label": "BẬT LÙI", "icon": "leap", "color": (255, 222, 84), "cost": 15, "cooldown": 2500,
             "text": "Nhảy ngược hướng con trỏ để giữ khoảng cách."},
            {"slot": "E", "skill": "trap", "label": "BẪY", "icon": "trap", "color": (120, 226, 214), "cost": 25, "cooldown": 7000,
             "text": "Đặt vùng làm địch chậm đi một nửa (boss chậm 30%)."},
            {"slot": "Q", "skill": "pierce", "label": "XUYÊN", "icon": "pierce", "color": (196, 150, 255), "cost": 30, "cooldown": 3000,
             "text": "Viên đạn xuyên qua mọi địch trên đường bay."},
            {"slot": "RMB", "skill": "charge", "label": "TÍCH LỰC", "icon": "charge", "color": (255, 236, 150), "cost": 25, "cooldown": 4000,
             "text": "Giữ tới 1 giây rồi thả: càng lâu càng đau."},
        ),
    },
}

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

# --- Chế độ vô tận. Đợt n tính bằng công thức trong waves.py từ các số dưới đây ---
ENDLESS_COUNT = (6, 2, 45)      # Số địch: (gốc, thêm mỗi đợt, nhiều nhất)
ENDLESS_SHARES = {"kamikaze": (2, 0.25), "sniper": (3, 0.22)} # loại -> (có từ đợt mấy, chiếm bao nhiêu phần). Còn lại là tank thường
ENDLESS_BOSS_EVERY = 5          # Cứ chừng này đợt có một boss
ENDLESS_BOSS_ESCORT = 0.7       # Đợt có boss thì số địch khác chỉ còn chừng này
# (từ đợt s, a, b): đợt n nhân 1 + a*(n-s) + b*(n-s)^2, tăng chậm rồi nhanh dần. Máu giữ nguyên tới đợt 5: chỉ nhích lên
# một chút là Xạ Thủ đã phải bắn thêm một viên cho mỗi địch
ENDLESS_HP_GROWTH = (5, 0.055, 0.002)
ENDLESS_DAMAGE_GROWTH = (1, 0, 0.002)
ENDLESS_FIRE_PACE = (0.985, 0.6)    # Khoảng nghỉ giữa hai phát bắn: nhân thêm chừng này mỗi đợt, không dưới mức thứ hai
ENDLESS_MORE_ENEMIES = 6        # Cứ chừng này đợt thì thêm một địch cùng lúc trên map
ENDLESS_MAX_ENEMIES = 10
ENDLESS_BOSS_HP_GROWTH = 1.5    # Máu boss sau so với boss trước
ENDLESS_TWO_CALLS_FROM = 3      # Từ boss thứ mấy thì gọi Kamikaze hai lần
ENDLESS_SECOND_CALL = 0.25      # Lần gọi thứ hai khi máu còn dưới chừng này
ENDLESS_WAVE_HEAL = 0.5         # Xong một đợt hồi chừng này thanh máu gốc của tank
ENDLESS_SPAWN_DELAY = 2000      # Chọn nâng cấp và đếm 3-2-1 xong, chờ thêm bấy lâu mới ra địch

# --- Nâng cấp sau mỗi đợt vô tận, chỉ có tác dụng trong ván đó ---
# weight: bậc nào ra nhiều hơn; step: tác dụng mỗi lần chọn, các lần cộng thẳng vào nhau; limit: cộng dồn nhiều nhất mấy lần
UPGRADE_CARDS = 3
EXTRA_BULLET_SHARE = 0.3        # Viên đạn thêm gây chừng này sát thương
EXTRA_BULLET_ANGLE = 7          # Lệch khỏi viên giữa chừng này độ
UPGRADE_TIERS = {
    "Thường": {"color": (178, 192, 184), "weight": 60},
    "Hiếm": {"color": (92, 168, 255), "weight": 30},
    "Huyền thoại": {"color": (255, 196, 64), "weight": 10},
}
UPGRADES = {
    "max_hp": {"name": "Máu tối đa", "tier": "Thường", "icon": "cross", "step": 0.2, "limit": 5, "text": "Thanh máu dài thêm {step:.0%} và hồi luôn phần đó"},
    "heal": {"name": "Hồi máu", "tier": "Thường", "icon": "repair", "step": 20, "limit": 4, "text": "Xong mỗi đợt hồi thêm {step} máu"},
    "speed": {"name": "Tốc độ", "tier": "Thường", "icon": "dash", "step": 0.06, "limit": 4, "text": "Xe chạy nhanh hơn {step:.0%}"},
    "bullet_speed": {"name": "Tốc độ đạn", "tier": "Thường", "icon": "pierce", "step": 0.15, "limit": 3, "text": "Mọi loại đạn bay nhanh hơn {step:.0%}"},
    "max_mp": {"name": "Năng lượng", "tier": "Thường", "icon": "bolt", "step": 30, "limit": 3, "text": "Thêm {step} năng lượng tối đa"},
    "regen": {"name": "Hồi năng lượng", "tier": "Thường", "icon": "recharge", "step": 0.25, "limit": 4, "text": "Năng lượng hồi nhanh hơn {step:.0%}"},
    "damage": {"name": "Sát thương", "tier": "Hiếm", "icon": "blast", "step": 0.15, "limit": 5, "text": "Mọi đòn đau hơn {step:.0%}, kể cả kỹ năng"},
    "fire_rate": {"name": "Tốc độ bắn", "tier": "Hiếm", "icon": "rapid", "step": 0.12, "limit": 5, "text": "Bắn đạn thường nhanh hơn {step:.0%}"},
    "cooldown": {"name": "Hồi chiêu", "tier": "Hiếm", "icon": "clock", "step": 0.07, "limit": 4, "text": "Kỹ năng hồi chiêu nhanh hơn {step:.0%}"},
    "toughness": {"name": "Giảm sát thương", "tier": "Hiếm", "icon": "armor", "step": 0.07, "limit": 4, "text": "Nhận ít hơn {step:.0%} sát thương"},
    "steal": {"name": "Hút máu", "tier": "Huyền thoại", "icon": "drop", "step": 2, "limit": 2, "text": "Hồi {step} máu mỗi khi hạ một địch"},
    "extra": {"name": "Thêm đạn", "tier": "Huyền thoại", "icon": "spread", "step": 1, "limit": 2, "text": f"Đạn thường và CHÙM có thêm một viên, gây {EXTRA_BULLET_SHARE:.0%} sát thương"},
}
UPGRADE_REPAIR = {"name": "Sửa gấp", "tier": "Thường", "icon": "cross", "step": 40, "limit": 0, "text": "Hồi ngay {step} máu"} # Khi không còn đủ nâng cấp
MAX_COVER = 0.5                 # Khiên, giáp, ẩn thân: dù giảm hồi chiêu tới đâu cũng không phủ quá chừng này thời gian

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
