"""Phát lần lượt từng tiếng trong sounds/ kèm tên để nghe và góp ý.

    python tools/preview_sounds.py                    mọi tiếng, theo từng nhóm
    python tools/preview_sounds.py shot_sniper hurt   chỉ những tiếng này
    python tools/preview_sounds.py music              mọi tên bắt đầu bằng "music"

Nhạc phát 8 giây cuối bài rồi vòng lại 6 giây đầu bài, để nghe được cả chỗ nối. Bấm Ctrl+C để dừng.
"""
import array
import os
import sys

os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "1"
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.stdout.reconfigure(encoding="utf-8")

import pygame

from audio import KINDS, TRACKS, Audio
from settings import *
from storage import Storage

GROUPS = {
    "TIẾNG BẮN": {"shot_player": "người chơi bắn thường", "shot_spread": "bắn chùm", "shot_homing": "đạn đuổi", "shot_tank": "tank địch",
                  "shot_sniper": "sniper", "shot_boss": "boss", "shot_heavy": "Thiết Giáp bắn thường", "shot_light": "Tốc Chiến bắn thường",
                  "shot_marksman": "Xạ Thủ bắn thường", "shot_blast": "đạn nổ", "shot_pierce": "đạn xuyên", "shot_charge": "phát tích lực"},
    "VA CHẠM VÀ NỔ": {"hit_wall": "đạn trúng tường", "hit_enemy": "bắn trúng địch", "hurt": "mình bị trúng", "explosion": "nổ thường", "boss_explosion": "boss nổ"},
    "KỸ NĂNG VÀ VẬT PHẨM": {"dash": "lướt", "shield_on": "bật khiên", "shield_block": "khiên chặn đạn", "pickup_hp": "nhặt máu", "pickup_mp": "nhặt năng lượng",
                            "pickup_star": "nhặt sao", "no_energy": "không đủ năng lượng", "ram": "húc", "ram_hit": "húc trúng địch", "armor_on": "bật giáp",
                            "repair": "sửa chữa", "stealth": "tàng hình", "rapid": "bắn nhanh", "mine_place": "thả mìn", "leap": "bật lùi", "trap": "đặt bẫy",
                            "charge": "đang tích lực"},
    "CẢNH BÁO": {"sniper_aim": "sniper đang ngắm", "kamikaze_beep": "Kamikaze lao tới, dồn dần", "heartbeat": "sắp hết máu", "boss_appear": "boss xuất hiện",
                 "boss_charge": "boss tụ đòn"},
    "GIAO DIỆN": {"ui_hover": "di chuột vào nút", "ui_click": "bấm nút", "count_tick": "đếm ngược 3-2-1", "count_go": "hết đếm ngược", "wave_clear": "xong một đợt",
                  "victory": "thắng", "defeat": "thua"},
    "NHẠC NỀN": {"music_menu": "menu", "music_battle": "chiến đấu", "music_boss": "boss"},
}
REPEATS = {"kamikaze_beep": (480, 400, 330, 270, 220, 180, 150, 130, 120), "heartbeat": (HEARTBEAT_INTERVAL,) * 3, "count_tick": (1000,) * 3, "ui_hover": (200,) * 3}


def play(sound, volume):
    sound.set_volume(volume)
    channel = sound.play()
    while channel and channel.get_busy():
        pygame.time.wait(20)


def cut_around_loop(sound):
    """Đoạn cuối bài nối liền với đoạn đầu bài."""
    data = array.array("h", sound.get_raw())
    second = 44100 * 2 # Hai tai
    return pygame.mixer.Sound(buffer=(data[-8 * second:] + data[:6 * second]).tobytes())


def main():
    pygame.mixer.pre_init(44100, -16, 2, AUDIO_BUFFER, allowedchanges=0)
    storage = Storage()
    audio = Audio(storage)
    if not audio.open():
        return
    wanted = tuple(sys.argv[1:]) or ("",)
    try:
        for title, group in GROUPS.items():
            names = [name for name in group if name.startswith(wanted)]
            if names:
                print(f"\n== {title} ==")
            for name in names:
                versions = audio.sounds.get(name, [])
                print(f"  {name:15} {group[name]}" + (f"  ({len(versions)} bản)" if len(versions) > 1 else ""), flush=True)
                if name in TRACKS:
                    play(cut_around_loop(versions[0]), storage.music_volume)
                elif name in REPEATS:
                    for gap in REPEATS[name]:
                        versions[0].set_volume(storage.effects_volume)
                        versions[0].play()
                        pygame.time.wait(gap)
                else:
                    for sound in versions:
                        play(sound, storage.effects_volume)
                        pygame.time.wait(180)
                pygame.time.wait(450)
    except KeyboardInterrupt:
        print("\nĐã dừng.")


if __name__ == "__main__":
    main()
