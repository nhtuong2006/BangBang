🚀 Bang Bang 2D - Pygame Project
Một tựa game bắn xe tank 2D lấy cảm hứng từ siêu phẩm Bang Bang (Sixcube), được xây dựng hoàn toàn bằng thư viện Pygame. Game bao gồm hệ thống kỹ năng đa dạng, AI kẻ địch thông minh và cơ chế chiến thuật ẩn nấp trong bụi cỏ.

🌟 Tính năng nổi bật
Hệ thống Kỹ năng (Skills):

🚀 Lướt (Dash): Tăng tốc độ di chuyển tức thời để né đạn (Phím Space).

🛡️ Khiên (Shield): Chặn hoàn toàn sát thương từ kẻ địch trong thời gian ngắn (Phím E).

☄️ Bắn chùm (Spread Shot): Xả 3 viên đạn cùng lúc theo hình quạt (Phím Q).

🎯 Đạn đuổi (Homing Missile): Tự động tìm mục tiêu và bẻ lái tấn công kẻ địch gần nhất (Chuột phải).

Cơ chế Chiến thuật:

🌿 Bụi cỏ tàng hình (Stealth): Ẩn mình trong bụi cỏ để khiến kẻ địch mất dấu. Tuy nhiên, nếu bạn bắn súng sẽ bị lộ vị trí trong 1 giây.

🧱 Địa hình gạch đá: Hệ thống tường ngăn chặn di chuyển và đạn bắn.

Kẻ địch đa dạng (AI Enemies):

🟦 Tank Thường: Di chuyển và tấn công cơ bản.

🟪 Sniper (Bắn tỉa): Tầm bắn xa, đạn bay cực nhanh và sát thương cao.

🟧 Kamikaze (Cảm tử): Không bắn súng, di chuyển cực nhanh và lao thẳng vào người chơi để nổ tung.

Vật phẩm hỗ trợ (Items):

💚 Hồi máu (HP), 🟦 Hồi năng lượng (MP) và ⭐ Ngôi sao bất tử.

Hiệu ứng hình ảnh: Vết bánh xe in trên mặt đất, hiệu ứng nổ tung 8 giai đoạn, bụi cỏ và tường gạch được vẽ bằng thuật toán.

🎮 Hướng dẫn điều khiển
Hành động |	Phím điều khiển
Di chuyển |	W, A, S, D hoặc các phím mũi tên
Ngắm bắn | Di chuyển chuột
Bắn đạn thường |	Chuột trái (Left Click), giữ để bắn liên tục
Kỹ năng Đạn đuổi |	Chuột phải (Right Click)
Kỹ năng Lướt |	Space
Kỹ năng Khiên |	E
Kỹ năng Bắn chùm |	Q
Tạm dừng game |	ESC
Bắt đầu/Chơi lại |	ENTER / R

🛠 Yêu cầu hệ thống
Python 3.x
Thư viện Pygame

🚀 Cài đặt và Chạy game
Tải mã nguồn:
Bash
git clone https://github.com/username/bangbang-2d.git
cd bangbang-2d

Cài đặt thư viện:
Bash
pip install pygame

Chạy game:
Bash
python main.py

📁 Cấu trúc thư mục
main.py: Tệp thực thi chính, quản lý luồng game và menu.
tank.py: Logic điều khiển xe tank của người chơi.
enemy.py: Trí tuệ nhân tạo (AI) và các loại kẻ địch.
bullet.py: Quản lý các loại đạn và quỹ đạo bay.
effects.py: Xử lý hiệu ứng nổ và vệt bánh xe.
bush.py & wall.py: Xử lý đồ họa môi trường.
settings.py: Các thông số cài đặt chung (kích thước map, màu sắc, FPS) và toàn bộ số cân bằng (tốc độ, máu, sát thương, hồi chiêu).
assets.py: Nạp và cache ảnh.
game_clock.py: Đồng hồ gameplay, dừng lại khi tạm dừng.
tests/: Test tự động cho phần logic.

🧪 Chạy test
Bash
pip install pytest
python -m pytest

📝 Đóng góp
Nếu bạn có ý tưởng hay muốn cải thiện game (thêm loại tank mới, map mới...), hãy thoải mái tạo Pull Request hoặc mở Issue nhé!

Chúc bạn chơi game vui vẻ! 🎮✨
