🚀 Bang Bang 2D - Pygame Project
Một tựa game bắn xe tank 2D lấy cảm hứng từ siêu phẩm Bang Bang (Sixcube), được xây dựng hoàn toàn bằng thư viện Pygame. Game bao gồm hệ thống kỹ năng đa dạng, AI kẻ địch thông minh và cơ chế chiến thuật ẩn nấp trong bụi cỏ.

🎁 Chơi ngay trên Windows (không cần cài Python)
1. Tải BangBang.zip rồi giải nén ra một thư mục. Đừng mở game ngay bên trong file .zip.
2. Mở thư mục BangBang, bấm đúp vào BangBang.exe. Đừng tách BangBang.exe khỏi thư mục _internal nằm cạnh nó.
3. Windows có thể hiện bảng xanh "Windows protected your PC" vì game không có chữ ký số. Nếu bạn tin người gửi file thì bấm "More info" rồi "Run anyway". Một số phần mềm diệt virus cũng có thể cảnh báo nhầm.

Bấm "Bắt đầu", chọn tank và map rồi "Vào trận". Lần đầu chơi, game chọn sẵn Thiết Giáp và mức Dễ, rồi chỉ cách điều khiển ngay trong trận trước khi địch ra (ENTER để bỏ qua). Muốn tập lại thì mở Hướng dẫn rồi bấm "Tập lái". Các phím nằm ở mục Hướng dẫn điều khiển bên dưới. Kỷ lục lưu ở %APPDATA%\BangBang\save.json nên chép bản mới đè lên bản cũ không mất gì.

Nếu game bị lỗi và tự đóng, một hộp thông báo sẽ chỉ chỗ file %APPDATA%\BangBang\crash.log. Hãy gửi file đó cho tác giả, kèm vài chữ về việc bạn đang làm lúc game lỗi. File ghi thời gian, phiên bản game, hệ điều hành và lỗi; tên đăng nhập Windows đã được che đi.

🌟 Tính năng nổi bật
Bốn loại tank, mỗi loại 4 kỹ năng riêng, cùng dùng các phím Space, E, Q và chuột phải:

⚖️ Cân Bằng (100 máu): Lướt né đạn, Khiên chặn mọi sát thương, bắn Chùm 3 viên, đạn Đuổi tự bẻ lái.

🛡️ Thiết Giáp (140 máu, chậm, đạn đau nhưng bắn chậm): Húc đẩy lùi địch, Giáp giảm 60% sát thương, Đạn nổ lan, Sửa chữa hồi máu dần.

⚡ Tốc Chiến (80 máu, nhanh, bắn dồn dập nhưng nhẹ): Lướt x2 trữ được hai lần, Ẩn thân (bắn là lộ), Bắn dồn gấp đôi tốc độ, thả Mìn.

🎯 Xạ Thủ (100 máu, đạn nhanh và đau): Bật lùi ngược hướng con trỏ, Bẫy làm chậm, đạn Xuyên mọi địch trên đường bay, Tích lực (giữ chuột phải rồi thả).

Boss không bị đẩy lùi và chỉ chậm đi tối đa 30%.

Bấm "Bắt đầu" để mở màn chọn tank: xem chỉ số từng xe, rê chuột vào biểu tượng kỹ năng để đọc giải thích. Nhãn trên thẻ cho biết xe dễ hay khó chơi. Game nhớ tank, map và độ khó bạn chọn lần trước.

Ba map, chọn ngay dưới hàng thẻ tank:

🌳 Đồng Cỏ: map đầu tiên, tường và bụi cỏ xen kẽ.

🏜️ Sa Mạc: rộng thoáng, ít tường, nhiều cụm đá nhỏ để nấp. Quanh map là vách đá.

🏚️ Thành Phố Đổ Nát: nhiều ngõ và góc cua, có vài khoảng trống đủ rộng để đánh boss.

💡 Khi thua, bảng kết quả cho biết bạn bị loại địch nào hạ và cách đối phó với nó.

Cơ chế Chiến thuật:

🌿 Bụi cỏ tàng hình (Stealth): Ẩn mình trong bụi cỏ để khiến kẻ địch mất dấu. Tuy nhiên, nếu bạn bắn súng sẽ bị lộ vị trí trong 1 giây.

🧱 Địa hình gạch đá: Hệ thống tường ngăn chặn di chuyển và đạn bắn.

Kẻ địch đa dạng (AI Enemies):

🟦 Tank Thường: Tuần tra, thấy bạn thì đuổi, vào tầm 350px thì vừa bắn vừa di chuyển ngang.

🟪 Sniper (Bắn tỉa): Giữ khoảng cách khoảng 300px, đạn nhanh và sát thương cao. Chỉ khóa mục tiêu khi cả thân xe đã hiện trên màn hình của bạn; tia ngắm đỏ hiện 0,8 giây trước khi bắn: thấy tia là phải né. Tối đa 2 xe cùng lúc.

🟧 Kamikaze (Cảm tử): Không bắn súng, chạy nhanh hơn bạn, biết vòng qua tường và tăng tốc khi còn dưới 250px. Hãy bắn hạ hoặc lướt để né.

Địch không nhìn xuyên tường và không thấy bạn trong bụi cỏ (trừ khi bạn vừa bắn hoặc chúng ở rất gần). Mất dấu bạn thì chúng tìm quanh chỗ thấy lần cuối, bị bắn lén thì đi tìm theo hướng đạn. Xe yếu máu sẽ rút ra sau tường một lúc rồi quay lại đánh.

Năm đợt địch:

🌊 Đợt 1 chỉ có tank thường, đợt 2 thêm Kamikaze, từ đợt 3 thêm Sniper. Xong mỗi đợt bạn được nghỉ 5 giây, hồi 25 máu và đầy năng lượng. Hạ hết đợt 5 thì boss xuất hiện.

👹 Boss Trùm Thiết Giáp: xe to gấp đôi xe bạn, 900 máu, chậm nhưng không bao giờ rút lui và luôn tìm được chỗ bắn tới bạn. Hai đòn luân phiên là chùm 5 viên hình quạt và vòng 12 viên quanh thân; vùng đỏ trên đất hiện đúng đường đạn 0,8 giây trước khi bắn. Đứng cách boss từ 300px thì lách được qua khe giữa hai viên, gần hơn thì phải dùng khiên hoặc lướt. Dưới nửa máu boss bốc khói, ra đòn nhanh hơn 30% và gọi thêm 2 Kamikaze. Hạ được boss là thắng, nhưng chết cùng lúc với nó vẫn là thua.

♾️ Chế độ Vô tận: mở khóa sau khi thắng chế độ thường một lần, ở map và độ khó nào cũng được. Địch đông và mạnh dần, tối đa 10 xe cùng lúc, cứ 5 đợt có một boss mạnh hơn boss trước. Từ boss thứ ba, nó gọi Kamikaze hai lần. Địch bắt đầu dày máu hơn từ đợt 6. Xong mỗi đợt hồi nửa thanh máu gốc của tank. Không có màn chiến thắng, ván chỉ kết thúc khi bạn bị hạ. Bảng kết quả cho biết thời gian sống (không tính lúc tạm dừng và chọn nâng cấp), số địch và số boss đã hạ.

🃏 Nâng cấp (chỉ ở chế độ Vô tận): xong mỗi đợt, trận đấu dừng lại và hiện 3 thẻ, bạn chọn một bằng chuột hoặc phím 1 - 3, không giới hạn thời gian. Có 12 loại chia ba bậc Thường, Hiếm, Huyền thoại, mỗi loại chỉ cộng dồn được vài lần. Dù giảm hồi chiêu tới đâu, khiên, giáp và ẩn thân cũng không phủ quá nửa thời gian. Chơi lại là hết sạch. Những gì đã chọn hiện ở màn tạm dừng và bảng kết quả, rê chuột vào để xem tác dụng.

⚖️ Độ khó Dễ / Vừa / Khó thay đổi sát thương của địch (x0.6 / x1 / x1.2), số địch cùng lúc (5 / 6 / 8), tốc độ phản xạ, độ chính xác và nhịp bắn.

Vật phẩm hỗ trợ (Items):

💚 Hồi máu (chữ thập), 🟦 Hồi năng lượng (tia sét) và ⭐ Ngôi sao bất tử. Vật phẩm nhấp nháy trong 3 giây cuối trước khi biến mất.

Dễ nhìn khi chiến đấu:

🎯 Đạn của bạn tròn, màu vàng hoặc xanh; đạn địch là mũi nhọn đỏ/hồng có viền tối.

🩸 Trúng đạn thì viền màn hình chớp đỏ, đậm hơn ở phía đạn bay tới. Dưới 30% máu viền đỏ nhịp nhẹ và thanh máu nhấp nháy.

🗺️ Bản đồ nhỏ ở góc dưới bên phải và mũi tên đỏ chỉ 3 địch gần nhất ngoài màn hình. Địch đang nấp trong bụi không hiện ở cả hai chỗ.

Âm thanh:

🔊 Mỗi loại súng một tiếng riêng, tiếng ở xa thì nhỏ hơn và lệch trái/phải theo vị trí. Có cảnh báo khi sniper ngắm, Kamikaze lao tới (bíp dồn dần), boss tụ đòn và khi bạn sắp hết máu. Nhạc nền đổi theo menu, chiến đấu và boss. Địch nấp trong bụi không bị lộ vị trí qua tiếng. Máy không có loa thì game vẫn chạy, chỉ im lặng.

🏆 Chỉnh âm lượng nhạc và hiệu ứng ở menu hoặc màn tạm dừng. Điểm cao nhất và đợt xa nhất được lưu riêng cho từng map và từng độ khó, kèm tank đã dùng. Chế độ Vô tận có kỷ lục riêng, không giới hạn số đợt, xem ở menu và màn chọn tank. Kỷ lục từ bản 1.1 trở về trước là của Đồng Cỏ. Cài đặt và kỷ lục nằm trong save.json ở thư mục người dùng (Windows: %APPDATA%\BangBang); xóa file này là về mặc định.

Hiệu ứng hình ảnh: Vết bánh xe in trên mặt đất, hiệu ứng nổ tung 8 giai đoạn, bụi cỏ và tường gạch được vẽ bằng thuật toán.

🎮 Hướng dẫn điều khiển
Hành động |	Phím điều khiển
Di chuyển |	W, A, S, D hoặc các phím mũi tên
Ngắm bắn | Di chuyển chuột
Bắn đạn thường |	Chuột trái (Left Click), giữ để bắn liên tục
Kỹ năng 1 (Lướt / Húc / Lướt x2 / Bật lùi) |	Space
Kỹ năng 2 (Khiên / Giáp / Ẩn thân / Bẫy) |	E
Kỹ năng 3 (Chùm / Đạn nổ / Bắn dồn / Xuyên) |	Q
Kỹ năng 4 (Đuổi / Sửa / Mìn / Tích lực) |	Chuột phải (Right Click)
Tạm dừng game |	ESC (tự tạm dừng khi bạn chuyển sang cửa sổ khác hoặc thu nhỏ game). Chơi tiếp thì game đếm 3-2-1 trước khi chạy
Bắt đầu/Chơi lại |	ENTER / R (R dùng được cả khi tạm dừng, game sẽ hỏi lại)
Về menu (khi tạm dừng hoặc hết trận) |	Q (đang chơi dở thì game hỏi lại trước khi bỏ ván)
Bật/tắt toàn màn hình |	F11
Tắt/mở tiếng |	M
Mở hướng dẫn (ở menu hoặc khi tạm dừng) |	H, rồi T để vào tập lái
Bỏ qua phần tập lái |	ENTER
Các nút trong menu | Chuột trái hoặc phím ghi trên nút
Vào chế độ Vô tận (ở menu, sau khi mở khóa) |	V
Chọn nâng cấp (giữa hai đợt vô tận) |	1 / 2 / 3 hoặc bấm vào thẻ
Chọn độ khó Dễ/Vừa/Khó (ở menu) |	1 / 2 / 3
Chọn tank (ở màn chọn tank) |	1 - 4, phím ← → hoặc bấm vào thẻ, rồi ENTER để vào trận
Chọn map (ở màn chọn tank) |	Phím ↑ ↓ hoặc bấm vào ảnh map

🛠 Chạy từ mã nguồn
Cần Python 3.9 - 3.13 (pygame 2.6.1 chưa có bản cài sẵn cho Python mới hơn).
Bash
git clone https://github.com/nhtuong2006/BangBang.git
cd BangBang
pip install -r requirements.txt
python main.py

📦 Đóng gói thành .exe (Windows)
Ra bản mới thì tăng VERSION ở đầu settings.py trước. Số này hiện ở góc menu và trong crash.log.

Bấm đúp vào build.bat, hoặc chạy trong cửa sổ lệnh:
Bash
build.bat

Lần đầu mất khoảng một phút và cần mạng để tải pygame, PyInstaller vào thư mục riêng .venv-build, không đụng tới Python của máy. Kết quả:
dist/BangBang/BangBang.exe: chơi thử.
dist/BangBang.zip: gửi cho bạn bè.

Thêm ảnh mới vào game thì ghi tên ảnh vào IMAGES trong tools/build_exe.py, nếu quên thì test sẽ báo. Không commit dist/, build/ và .venv-build/.

📁 Cấu trúc thư mục
main.py: Tệp thực thi chính, quản lý luồng game.
menu.py: Menu chính, màn tạm dừng, thắng/thua và các nút bấm.
widgets.py: Nút bấm và thanh kéo dùng chung.
overlays.py: Các bảng mở đè lên màn hình (bảng hỏi lại).
guide.py: Màn hướng dẫn. Kỹ năng và con số lấy thẳng từ settings.py nên luôn khớp với game.
tutorial.py: Gợi ý trong trận của ván đầu tiên, dùng chung chữ và hình với guide.py.
hud.py: HUD trong trận (điểm, máu và năng lượng, kỹ năng, bản đồ nhỏ, mũi tên chỉ địch, tâm ngắm). Khung nào che xe thì tự mờ đi.
ui.py: Khối dựng chung của giao diện: chữ, khung bo góc, thanh máu, icon vẽ bằng code.
command.py: Lệnh điều khiển một chiếc tank trong một khung hình (hướng đi, góc ngắm, bắn, kỹ năng).
game_loop.py: Bước thời gian cố định, để tốc độ game không phụ thuộc FPS của máy.
player_input.py: Đổi bàn phím và chuột thành lệnh.
ai.py: AI của địch, đổi những gì nhìn thấy thành lệnh. Không vẽ gì.
waves.py: Các đợt địch và khoảng nghỉ giữa đợt. Thành phần từng đợt khai báo ở WAVES trong settings.py, chế độ vô tận tính theo công thức từ các số ENDLESS_ cũng ở đó.
pathfinding.py: Tìm đường A* trên lưới 40px.
base_tank.py: Phần chung của mọi xe tank (di chuyển, va chạm, vệt bánh, vẽ thân xe).
renderer.py: Vẽ thế giới trong trận theo thứ tự lớp (nền, vệt bánh, bóng, tường, xe, bụi cỏ, đạn, nổ).
fx.py: Hiệu ứng (chớp lửa, tia lửa, khói, mảnh vỡ, vết cháy, bóng mờ, rung, viền đỏ, số sát thương). Chỉ là hình ảnh, không ảnh hưởng lối chơi.
audio.py: Âm thanh. Game báo sự kiện giống như với fx.py; lớp này lo vị trí, số tiếng cùng lúc, ưu tiên cảnh báo và chuyển nhạc.
storage.py: Lưu cài đặt và kỷ lục (theo chế độ, map và độ khó) vào thư mục người dùng.
sounds/: Các file .wav do tools/make_sounds.py tạo ra, không tải từ đâu về.
tank.py: Xe của người chơi và các kỹ năng.
tanks.py: Đọc bảng TANKS trong settings.py. Thêm tank mới từ các kỹ năng có sẵn chỉ cần thêm một mục vào TANKS; kỹ năng hoàn toàn mới thì viết thêm trong tank.py.
tank_cards.py: Các thẻ và ô giải thích kỹ năng ở màn chọn tank.
map_cards.py: Các thẻ chọn map, ảnh thu nhỏ vẽ từ dữ liệu trong maps.py.
upgrades.py: Các nâng cấp của chế độ vô tận và cách chia thẻ. Khai báo ở UPGRADES trong settings.py, tác dụng viết ở Tank.add_upgrade() trong tank.py.
upgrade_cards.py: Thẻ nâng cấp và hàng biểu tượng những gì đã chọn.
gadgets.py: Mìn và bẫy đặt trên đất.
enemy.py: Các loại kẻ địch. Thêm loại mới bằng cách tạo lớp con rồi đưa vào ENEMY_TYPES trong main.py. Boss cũng ở đây.
bullet.py: Quản lý các loại đạn và quỹ đạo bay.
effects.py: Xử lý hiệu ứng nổ và vệt bánh xe.
maps.py: Dữ liệu từng map: tường, bụi cỏ, chỗ xuất phát, màu nền, ảnh tường, viền ngoài. Thêm map mới chỉ cần thêm một mục ở đây: màn chọn tự có thêm thẻ. Rồi chạy test để biết map có chỗ nào đi không lọt, hoặc màu nền làm chìm xe và đạn.
bush.py & wall.py: Xử lý đồ họa môi trường.
settings.py: Các thông số cài đặt chung (kích thước map, màu sắc, FPS), thông số hình ảnh (bóng đổ, độ mờ bụi cỏ, tối góc, số hạt hiệu ứng; đặt SCREEN_SHAKE = False để tắt rung màn hình) và toàn bộ số cân bằng (tốc độ, máu, sát thương, hồi chiêu).
assets.py: Nạp, co giãn, xoay và cache ảnh.
icon.py: Vẽ icon của cửa sổ và file .exe từ ảnh tank.
build.bat & tools/build_exe.py: Đóng gói thành .exe và .zip.
crash.py: Ghi lỗi làm game sập vào crash.log và báo cho người chơi.
game_clock.py: Đồng hồ gameplay, dừng lại khi tạm dừng.
tests/: Test tự động cho phần logic.

🧪 Chạy test
Bash
pip install pytest
python -m pytest

Chạy giả lập 20 trận mỗi độ khó với người chơi giả để kiểm tra cân bằng và AI (tỉ lệ thắng, đợt đạt được, sát thương theo loại địch, số bot kẹt, FPS):
Bash
python tools/simulate.py 20

So sánh bốn tank với cùng một loạt trận (số trận mỗi tank, độ khó). Người chơi giả biết dùng kỹ năng của từng tank:
Bash
python tools/simulate.py tanks 30 Vừa

Hai lệnh trên chạy ở Đồng Cỏ. Thêm mã hoặc tên map để chạy ở map khác (meadow, desert, city):
Bash
python tools/simulate.py 20 desert
python tools/simulate.py tanks 30 Vừa "Thành Phố Đổ Nát"

So sánh các map với nhau, đủ bốn tank ở mỗi map (30 trận mỗi tank mất vài phút):
Bash
python tools/simulate.py maps 30 Vừa

Chế độ vô tận: người chơi giả chọn nâng cấp ngẫu nhiên. Lệnh đầu báo đợt trung bình, thời gian mỗi ván, khung hình ở đợt 30; lệnh sau cho sẵn từng nâng cấp để tìm cái quá mạnh (vài phút mỗi lệnh):
Bash
python tools/simulate.py endless 13 Vừa
python tools/simulate.py upgrades 6 Vừa

Chụp một cảnh cố định có đủ các loại xe, đạn, vật phẩm để kiểm tra đồ họa và các màn hình menu (lưu ra anh_chup.png, anh_chup_2.png, anh_chup_menu.png, bốn góc map, lúc sắp hết máu, lúc đông đạn, các cảnh boss, và mỗi map một cảnh đông đạn, một cảnh boss, một ảnh toàn cảnh):
Bash
python tools/screenshot.py

Nghe thử lần lượt từng tiếng kèm tên (thêm tên để chỉ nghe tiếng đó, ví dụ shot_sniper hoặc music):
Bash
python tools/preview_sounds.py

Muốn đổi một tiếng thì sửa hàm cùng tên trong tools/make_sounds.py rồi tạo lại:
Bash
python tools/make_sounds.py shot_sniper

📝 Đóng góp
Nếu bạn có ý tưởng hay muốn cải thiện game (thêm loại tank mới, map mới...), hãy thoải mái tạo Pull Request hoặc mở Issue nhé!

Chúc bạn chơi game vui vẻ! 🎮✨
