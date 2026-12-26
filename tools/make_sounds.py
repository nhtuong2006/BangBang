"""Tự tổng hợp mọi âm thanh của game bằng thư viện chuẩn của Python rồi lưu vào sounds/.

    python tools/make_sounds.py [tên...]     (không ghi tên thì tạo tất cả)

Mỗi tiếng có seed cố định nên chạy lại ra đúng file cũ. Tiếng hay lặp có vài bản (_1, _2, _3) lệch
nhau chút cao độ. Mọi tiếng được chỉnh về độ to khai báo ở SOUNDS, đỉnh không vượt PEAK.
Nhạc viết vào bộ đệm vòng: nốt ngân quá cuối bài thì ngân tiếp ở đầu bài, nên lặp không có chỗ nối.
"""
import array
import functools
import math
import os
import random
import sys
import wave
from concurrent.futures import ProcessPoolExecutor

RATE = 44100
PEAK = 0.85
FOLDER = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "sounds")
TAU = 2 * math.pi


# ----------------------------------------------------------------------
# Khối dựng: mọi hàm nhận và trả về danh sách số thực
# ----------------------------------------------------------------------
def tone(seconds, start, end=None, decay=6.0, harmonics=(1.0,), attack=0.002, curve=3.0, vibrato=(0, 0)):
    """Nốt có cao độ trượt từ start về end, tắt dần. decay càng to tắt càng nhanh."""
    end = start if end is None else end
    count, phase, out = int(seconds * RATE), 0.0, []
    total = sum(harmonics)
    for i in range(count):
        t = i / RATE
        frequency = end + (start - end) * math.exp(-curve * t / seconds * 2)
        frequency *= 1 + vibrato[1] * math.sin(TAU * vibrato[0] * t)
        phase += TAU * frequency / RATE
        level = min(1, t / attack) * math.exp(-decay * t) * min(1, (count - i) / 200)
        out.append(level * sum(h * math.sin(phase * (k + 1)) for k, h in enumerate(harmonics) if h) / total)
    return out


def noise(rng, seconds, low=0, high=20000, decay=10.0, attack=0.001):
    """Tiếng rít hoặc ù: nhiễu trắng chỉ giữ dải tần từ low tới high."""
    count, out = int(seconds * RATE), []
    keep_low, keep_high = 1 - math.exp(-TAU * high / RATE), 1 - math.exp(-TAU * low / RATE)
    a = b = c = 0.0
    for i in range(count):
        t = i / RATE
        a += keep_low * (rng.uniform(-1, 1) - a)
        b += keep_low * (a - b)
        c += keep_high * (b - c)
        out.append((b - c) * min(1, t / attack) * math.exp(-decay * t) * min(1, (count - i) / 200))
    return out


def sweep_noise(rng, seconds, start, end):
    """Tiếng gió vút: dải tần trượt, to dần rồi nhỏ dần."""
    count, out, a, b = int(seconds * RATE), [], 0.0, 0.0
    for i in range(count):
        x = i / count
        keep = 1 - math.exp(-TAU * (start + (end - start) * x) / RATE)
        a += keep * (rng.uniform(-1, 1) - a)
        b += keep * 0.25 * (a - b)
        out.append((a - b) * math.sin(math.pi * x) ** 1.3)
    return out


def mix(*layers):
    """Trộn các lớp (độ to, trễ bao nhiêu giây, tiếng)."""
    out = [0.0] * max(int(delay * RATE) + len(sound) for _, delay, sound in layers)
    for level, delay, sound in layers:
        offset = int(delay * RATE)
        for i, value in enumerate(sound):
            out[offset + i] += level * value
    return out


def drive(sound, amount):
    """Làm dày tiếng bằng cách ép mềm phần đỉnh."""
    top = max(map(abs, sound)) or 1
    return [math.tanh(amount * value / top) for value in sound]


def echo(sound, delay, level, times):
    return mix(*[(level ** k, delay * k, sound) for k in range(times + 1)])


def notes(pitches, step, length, **style):
    """Vài nốt nối nhau, cao độ tính bằng số MIDI."""
    return mix(*[(1, i * step, tone(length, midi(pitch), **style)) for i, pitch in enumerate(pitches)])


def midi(pitch):
    return 440 * 2 ** ((pitch - 69) / 12)


# ----------------------------------------------------------------------
# Tiếng bắn. p là hệ số cao độ của từng bản
# ----------------------------------------------------------------------
def shot_player(rng, p):
    """Gọn, tầm trung, nẩy."""
    return drive(mix((1, 0, tone(0.17, 620 * p, 130 * p, 20, (1, 0.4, 0.2), curve=5)), (0.5, 0, noise(rng, 0.06, 900, 6000, 60))), 1.6)


def shot_tank(rng, p):
    """Trầm và đục, như nghe qua lớp thép."""
    return drive(mix((1, 0, tone(0.26, 210 * p, 62 * p, 13, (1, 0.5, 0.25))), (0.8, 0, noise(rng, 0.14, 120, 900, 24))), 2)


def shot_sniper(rng, p):
    """Đanh như roi quất rồi vang xa."""
    crack = mix((1, 0, noise(rng, 0.05, 2500, 14000, 70)), (0.9, 0, tone(0.12, 2600 * p, 420 * p, 26, (1, 0.5, 0.3), curve=6)))
    tail = echo(noise(rng, 0.28, 500, 3200, 13), 0.13, 0.55, 4)
    return mix((1, 0, crack), (0.35, 0.02, tail))


def shot_homing(rng, p):
    """Tên lửa phụt: cao độ đi lên, có rung."""
    return mix((0.8, 0, tone(0.42, 260 * p, 880 * p, 5, (1, 0, 0.35), attack=0.02, curve=1.2, vibrato=(26, 0.05))),
               (1.1, 0, sweep_noise(rng, 0.42, 900, 5200)))


def shot_spread(rng, p):
    """Ba tiếng nổ sát nhau, sáng hơn tiếng bắn thường."""
    one = [mix((1, 0, tone(0.13, f * p, 180 * p, 24, (1, 0.6, 0.4), curve=5)), (0.8, 0, noise(rng, 0.07, 1400, 9000, 45))) for f in (820, 930, 1060)]
    return drive(mix((1, 0, one[0]), (0.95, 0.038, one[1]), (0.9, 0.076, one[2])), 1.5)


def shot_boss(rng, p):
    """Loạt pháo nặng."""
    return drive(mix((1, 0, tone(0.55, 150 * p, 40 * p, 6, (1, 0.6, 0.35, 0.2))), (1, 0, noise(rng, 0.4, 80, 1500, 10)), (0.4, 0, noise(rng, 0.06, 1500, 8000, 50))), 2.6)


def shot_heavy(rng, p):
    """Pháo lớn: đục và dày hơn tiếng bắn thường, vẫn sáng hơn tank địch."""
    return drive(mix((1, 0, tone(0.32, 380 * p, 74 * p, 11, (1, 0.6, 0.35), curve=5)), (0.8, 0, noise(rng, 0.16, 300, 3200, 26))), 2.4)


def shot_light(rng, p):
    """Tiếng tạch ngắn, nhẹ, để bắn dồn không mệt tai."""
    return drive(mix((1, 0, tone(0.09, 980 * p, 260 * p, 38, (1, 0.35), curve=5)), (0.45, 0, noise(rng, 0.04, 1800, 8000, 90))), 1.3)


def shot_marksman(rng, p):
    """Đanh, có đuôi gió ngắn."""
    return mix((1, 0, drive(mix((1, 0, tone(0.2, 1500 * p, 210 * p, 20, (1, 0.4, 0.2), curve=7)), (0.6, 0, noise(rng, 0.05, 2000, 10000, 60))), 1.6)),
               (0.35, 0.03, sweep_noise(rng, 0.24, 5200, 1200)))


def shot_blast(rng, p):
    """Súng cối: tiếng bụp trầm rồi vút đi."""
    return mix((1, 0, drive(tone(0.34, 260 * p, 88 * p, 10, (1, 0.5, 0.3)), 2.4)), (0.7, 0, noise(rng, 0.12, 250, 2200, 30)), (0.4, 0.06, sweep_noise(rng, 0.32, 700, 2600)))


def shot_pierce(rng, p):
    """Tia năng lượng xé qua."""
    return mix((1, 0, tone(0.36, 2300 * p, 520 * p, 9, (1, 0, 0.5, 0, 0.25), curve=2.2)), (0.7, 0, tone(0.36, 2330 * p, 530 * p, 9, (1, 0, 0.5), curve=2.2)),
               (0.6, 0, noise(rng, 0.1, 3000, 12000, 40)))


def shot_charge(rng, p):
    """Phóng hết lực đã tích: nặng ở dưới, sáng ở trên."""
    return drive(mix((1, 0, tone(0.5, 760 * p, 64 * p, 7, (1, 0.6, 0.35, 0.2), curve=4)), (0.5, 0, tone(0.4, 1900 * p, 640 * p, 9)), (0.7, 0, noise(rng, 0.22, 500, 6000, 18))), 2.2)


# --- Va chạm và nổ ---
def hit_wall(rng, p):
    """Đá vụn: khô và ngắn."""
    grains = [(rng.uniform(0.3, 0.7), rng.uniform(0.01, 0.09), noise(rng, 0.03, 1800 * p, 7000, 120)) for _ in range(6)]
    return mix((1, 0, noise(rng, 0.08, 500 * p, 3000 * p, 55)), *grains)


def hit_enemy(rng, p):
    """Kim loại kêu keng."""
    partials = mix(*[(level, 0, tone(0.2, f * p, None, d)) for f, level, d in ((740, 1, 20), (1187, 0.7, 26), (1913, 0.5, 34), (2790, 0.3, 44))])
    return mix((1, 0, partials), (0.8, 0, noise(rng, 0.04, 800, 6000, 80)))


def hurt(rng, p):
    """Cú đập nặng, hơi méo: phân biệt hẳn với lúc mình bắn trúng."""
    return drive(mix((1, 0, tone(0.3, 170 * p, 70 * p, 11, (1, 0.8, 0.6, 0.4))), (0.7, 0, tone(0.2, 311 * p, 233 * p, 14, (1, 0, 0.6))), (0.6, 0, noise(rng, 0.12, 200, 2400, 28))), 3)


def explosion(rng, p):
    return drive(mix((1, 0, noise(rng, 0.85, 40, 900 * p, 5.5, 0.004)), (0.9, 0, tone(0.5, 120 * p, 36 * p, 7)), (0.35, 0, noise(rng, 0.2, 900, 6000, 22))), 2.6)


def boss_explosion(rng, p):
    rumble = mix((1, 0, noise(rng, 2.1, 30, 650, 1.9, 0.004)), (1, 0, tone(1.3, 95, 28, 2.8, (1, 0.4))), (0.5, 0, noise(rng, 0.4, 900, 7000, 12)))
    return drive(mix((1, 0, rumble), (0.5, 0.16, noise(rng, 0.9, 60, 1100, 5)), (0.45, 0.37, noise(rng, 0.9, 60, 900, 5))), 3)


# --- Kỹ năng và vật phẩm ---
def dash(rng, p):
    return sweep_noise(rng, 0.3, 700 * p, 6500 * p)


def ram(rng, p):
    """Động cơ gầm lên rồi lao đi."""
    return drive(mix((1, 0, tone(0.45, 70 * p, 190 * p, 3, (1, 0.8, 0.6, 0.4, 0.3), attack=0.03, curve=1, vibrato=(34, 0.06))), (0.7, 0, sweep_noise(rng, 0.45, 300, 2600))), 2.2)


def ram_hit(rng, p):
    """Hai khối thép đâm nhau."""
    ring = mix(*[(level, 0, tone(0.4, f * p, None, d)) for f, level, d in ((233, 1, 11), (391, 0.8, 13), (647, 0.5, 17), (1043, 0.35, 24))])
    return drive(mix((1, 0, ring), (1, 0, noise(rng, 0.14, 100, 2600, 26)), (0.8, 0, tone(0.25, 130, 45, 13))), 2.4)


def armor_on(rng, p):
    """Các tấm thép khép lại: ba tiếng lách cách rồi khóa."""
    clank = lambda f, d: mix((1, 0, tone(0.16, f, None, d, (1, 0, 0.6, 0, 0.3))), (0.6, 0, noise(rng, 0.03, 900, 6000, 90)))
    return mix((0.6, 0, clank(520, 30)), (0.7, 0.08, clank(590, 30)), (0.8, 0.16, clank(660, 30)), (1, 0.27, mix((1, 0, clank(330, 12)), (0.8, 0, tone(0.3, 110, 80, 9)))))


def repair(rng, p):
    """Cờ lê vặn vài nhịp rồi báo xong."""
    click = lambda: mix((1, 0, noise(rng, 0.03, 1500, 7000, 110)), (0.6, 0, tone(0.05, 1300, 900, 60)))
    return mix(*[(0.6, i * 0.07, click()) for i in range(5)], (0.8, 0.38, notes((69, 76), 0.08, 0.34, decay=9, harmonics=(1, 0.3))))


def stealth(rng, p):
    """Âm chìm xuống, mờ dần."""
    return mix((1, 0, tone(0.7, 880, 220, 3.5, (1, 0.2), attack=0.06, curve=1.2, vibrato=(9, 0.02))), (0.6, 0.02, tone(0.7, 1320, 330, 4, attack=0.08, curve=1.2)),
               (0.6, 0, sweep_noise(rng, 0.65, 5000, 500)))


def rapid(rng, p):
    """Nòng súng quay nhanh dần."""
    return mix(*[(0.6 + 0.08 * i, at, mix((1, 0, tone(0.07, 420 + 85 * i, None, 40, (1, 0.5, 0.3))), (0.4, 0, noise(rng, 0.02, 2000, 8000, 120))))
                 for i, at in enumerate((0, 0.09, 0.165, 0.225, 0.275, 0.32, 0.36))])


def mine_place(rng, p):
    """Đặt xuống, rồi hai tiếng bíp nhỏ báo sẵn sàng."""
    return mix((1, 0, tone(0.12, 190 * p, 90 * p, 24, (1, 0.5))), (0.6, 0, noise(rng, 0.05, 400, 3000, 60)), (0.35, 0.2, tone(0.05, 1500, None, 25)), (0.35, 0.3, tone(0.05, 1500, None, 25)))


def leap(rng, p):
    """Phụt mạnh một cái rồi vút ngược."""
    return mix((1, 0, noise(rng, 0.16, 200, 2800, 20)), (0.9, 0.01, sweep_noise(rng, 0.3, 4800 * p, 700 * p)), (0.5, 0, tone(0.2, 300 * p, 120 * p, 14)))


def trap(rng, p):
    """Lưới điện trải ra rồi ngân rung."""
    return mix((0.8, 0, sweep_noise(rng, 0.25, 800, 4500)), (1, 0.1, tone(0.6, 392, 330, 5, (1, 0, 0.5, 0, 0.25), attack=0.02, vibrato=(22, 0.03))), (0.5, 0.1, tone(0.6, 588, 494, 6, attack=0.02)))


def charge(rng, p):
    """Tích lực: rít êm lên cao trong đúng một giây."""
    rise = mix((1, 0, tone(1.0, 180, 1040, 0.1, (1, 0.3, 0.12), attack=0.05, curve=0.4)), (0.35, 0, tone(1.0, 270, 1560, 0.1, attack=0.05, curve=0.4)))
    return [v * (0.3 + 0.7 * i / len(rise)) for i, v in enumerate(rise)]


def shield_on(rng, p):
    return mix((1, 0, tone(0.55, 330, 660, 5, (1, 0.3, 0.15), attack=0.03, curve=1.5)), (0.7, 0.05, tone(0.5, 495, 990, 5, attack=0.03, curve=1.5)), (0.25, 0, sweep_noise(rng, 0.4, 2000, 8000)))


def shield_block(rng, p):
    """Chuông thủy tinh: trong và cao, khác tiếng kim loại khi trúng địch."""
    return mix((1, 0, tone(0.35, 1568 * p, 1480 * p, 10)), (0.6, 0, tone(0.3, 2349 * p, None, 13)), (0.35, 0, noise(rng, 0.03, 3000, 12000, 90)))


def pickup_hp(rng, p):
    return notes((67, 72, 76), 0.07, 0.3, decay=11, harmonics=(1, 0.25))


def pickup_mp(rng, p):
    return notes((74, 81), 0.06, 0.34, decay=10, harmonics=(1, 0, 0.35))


def pickup_star(rng, p):
    return notes((72, 76, 79, 84, 88, 91), 0.065, 0.4, decay=8, harmonics=(1, 0.3, 0.12))


def no_energy(rng, p):
    return mix((1, 0, tone(0.1, 196, 180, 12, (1, 0.8, 0.6, 0.4))), (1, 0.12, tone(0.14, 147, 135, 12, (1, 0.8, 0.6, 0.4))))


# --- Cảnh báo ---
def sniper_aim(rng, p):
    """Rít lên cao dần trong lúc tia đỏ khóa mục tiêu (0,8 giây)."""
    return mix((1, 0, [v * (0.35 + 0.65 * i / 33000) for i, v in enumerate(tone(0.75, 900, 1900, 0.2, (1, 0.35), attack=0.02, curve=0.6, vibrato=(18, 0.02)))]))


def kamikaze_beep(rng, p):
    return mix((1, 0, tone(0.085, 1245, None, 8, (1, 0, 0.4))), (0.4, 0, tone(0.085, 622, None, 8, (1, 0, 0.4))))


def heartbeat(rng, p):
    beat = tone(0.16, 105, 52, 17, (1, 0.6, 0.35), attack=0.006)
    return mix((1, 0, beat), (0.7, 0.2, beat))


def boss_appear(rng, p):
    """Còi báo động hai hồi trên nền rền."""
    horn = mix(*[(1, 0, tone(0.62, midi(k), midi(k) * 0.97, 1.6, (1, 0.8, 0.6, 0.45, 0.3), attack=0.04)) for k in (45, 51, 57)])
    return drive(mix((1, 0, horn), (1, 0.72, horn), (0.6, 0, noise(rng, 1.4, 40, 220, 1.2, 0.1))), 1.8)


def boss_charge(rng, p):
    """Tụ lực dồn lên, dừng đúng lúc bắn (0,8 giây)."""
    rise = tone(0.78, 70, 330, 0.1, (1, 0.7, 0.5, 0.3), attack=0.05, curve=0.5, vibrato=(14, 0.03))
    return [v * (0.25 + 0.75 * (i / len(rise)) ** 1.5) for i, v in enumerate(mix((1, 0, rise), (0.5, 0, noise(rng, 0.78, 200, 1800, 0.1, 0.3))))]


# --- Giao diện ---
def ui_hover(rng, p):
    return tone(0.045, 1100, 1250, 45)


def ui_click(rng, p):
    return mix((1, 0, tone(0.08, 720, 480, 38, (1, 0.3))), (0.4, 0, noise(rng, 0.015, 2000, 9000, 150)))


def count_tick(rng, p):
    return tone(0.16, 660, None, 17, (1, 0.25))


def count_go(rng, p):
    return mix((1, 0, tone(0.42, 1320, None, 7, (1, 0.25))), (0.6, 0, tone(0.42, 990, None, 7)))


def wave_clear(rng, p):
    return notes((60, 64, 67, 72), 0.1, 0.55, decay=5.5, harmonics=(1, 0.45, 0.25, 0.1))


def victory(rng, p):
    lead = mix(*[(1, at, tone(length, midi(k), None, 2.6, (1, 0.5, 0.3, 0.15), attack=0.008))
                 for k, at, length in ((67, 0, 0.3), (67, 0.16, 0.3), (67, 0.32, 0.3), (72, 0.48, 0.9), (71, 0.92, 0.35), (74, 1.12, 0.35), (76, 1.32, 1.5))])
    chords = mix(*[(0.4, at, tone(length, midi(k), None, 1.8, (1, 0.4, 0.2), attack=0.02))
                   for ks, at, length in (((48, 55, 64), 0.48, 0.8), ((43, 55, 62), 0.92, 0.6), ((48, 60, 64, 67), 1.32, 1.6)) for k in ks])
    return mix((1, 0, lead), (0.8, 0, chords))


def defeat(rng, p):
    return mix(*[(1, at, tone(length, midi(k), midi(k) * 0.985, 2, (1, 0.45, 0.3, 0.12), attack=0.02))
                 for k, at, length in ((64, 0, 0.5), (60, 0.34, 0.5), (57, 0.68, 0.6), (52, 1.05, 1.5), (45, 1.05, 1.5))])


# ----------------------------------------------------------------------
# Nhạc nền
# ----------------------------------------------------------------------
class Loop:
    """Bộ đệm vòng dài đúng số phách. Nốt ngân quá cuối thì ghi tiếp vào đầu."""

    def __init__(self, bpm, bars):
        self.beat = 60 / bpm
        self.data = [0.0] * round(bars * 4 * self.beat * RATE)

    def add(self, beat, level, sound):
        data, size = self.data, len(self.data)
        start = round(beat * self.beat * RATE) % size
        for i, value in enumerate(sound, start):
            data[i % size] += level * value


@functools.lru_cache(maxsize=None)
def instrument(kind, pitch, seconds):
    if kind == "pluck":
        return tone(seconds, midi(pitch), None, 5, (1, 0.5, 0.22, 0.1), attack=0.004)
    if kind == "bass":
        return tone(seconds, midi(pitch), None, 3.5, (1, 0.7, 0.45, 0.25, 0.12), attack=0.006)
    if kind == "lead":
        return tone(seconds, midi(pitch), None, 2.2, (1, 0.1, 0.5, 0.08, 0.25), attack=0.012, vibrato=(5.5, 0.004))
    count = int(seconds * RATE) # Nền ngân dài, hai giọng hơi lệch nhau cho dày
    frequency = midi(pitch)
    return [0.5 * (math.sin(TAU * frequency * 0.9975 * i / RATE) + math.sin(TAU * frequency * 1.0025 * i / RATE))
            * math.sin(math.pi * i / count) ** 0.6 for i in range(count)]


def drums(seed):
    rng = random.Random(seed)
    return {"kick": tone(0.22, 130, 44, 15), "snare": mix((1, 0, noise(rng, 0.16, 900, 7000, 24)), (0.5, 0, tone(0.1, 210, 160, 25))),
            "hat": noise(rng, 0.045, 6000, 16000, 85), "tom": tone(0.3, 150, 70, 10, (1, 0.4))}


def music_menu(rng, p):
    """Chậm, ấm, chờ đợi."""
    loop = Loop(84, 8)
    chords = ((57, 60, 64), (53, 57, 60), (48, 55, 64), (55, 59, 62)) * 2
    melody = {0: 76, 3: 74, 4: 72, 8: 69, 11: 72, 12: 74, 16: 76, 19: 79, 22: 76, 24: 74, 28: 71, 30: 74}
    for bar, chord in enumerate(chords):
        for k in chord:
            loop.add(bar * 4, 0.34, instrument("pad", k, 3.6))
        loop.add(bar * 4, 0.5, instrument("bass", chord[0] - 12, 1.8))
        loop.add(bar * 4 + 2.5, 0.35, instrument("bass", chord[0] - 12, 0.9))
        for i, k in enumerate((0, 1, 2, 1, 0, 2, 1, 2)):
            loop.add(bar * 4 + i / 2, 0.2, instrument("pluck", chord[k] + 12, 0.7))
    for beat, k in melody.items():
        loop.add(beat, 0.26, instrument("lead", k, 1.6))
    return loop.data


def music_battle(rng, p):
    """Nhanh, đều, có trống nhưng không át tiếng súng."""
    loop, kit = Loop(126, 12), drums(11)
    roots = (45, 45, 41, 43, 45, 45, 41, 43, 38, 38, 41, 40)
    riff = (0, 0, 12, 0, 7, 0, 10, 7)
    for bar, root in enumerate(roots):
        minor = 3 if root in (45, 38, 40) else 4
        for i, step in enumerate(riff):
            loop.add(bar * 4 + i / 2, 0.42, instrument("bass", root + step - (12 if step else 0), 0.26))
        for k in (12, 12 + minor, 19):
            loop.add(bar * 4, 0.16, instrument("pad", root + k, 2.1))
        for i, k in enumerate((24, 19, 24 + minor, 19)):
            loop.add(bar * 4 + i + 0.5, 0.15, instrument("pluck", root + k, 0.35))
        for i in range(4):
            loop.add(bar * 4 + i, 0.62 if i % 2 == 0 else 0, kit["kick"])
            loop.add(bar * 4 + i, 0 if i % 2 == 0 else 0.4, kit["snare"])
            loop.add(bar * 4 + i + 0.5, 0.2, kit["hat"])
        loop.add(bar * 4 + 2.5, 0.4, kit["kick"])
    for beat, k, length in ((0, 69, 1), (3, 72, 0.6), (4, 71, 0.5), (6, 67, 0.8), (8, 69, 1), (11, 65, 0.6), (12, 67, 1.2),
                            (32, 74, 1), (35, 72, 0.5), (36, 69, 1), (40, 72, 0.8), (42, 69, 0.8), (44, 71, 1.4)):
        loop.add(beat, 0.2, instrument("lead", k, length))
    return loop.data


def music_boss(rng, p):
    """Căng: nhịp dồn, nửa cung chói tai, trống trầm."""
    loop, kit = Loop(148, 16), drums(12)
    roots = (40, 40, 41, 40, 40, 40, 43, 41, 40, 40, 41, 40, 46, 45, 43, 41)
    for bar, root in enumerate(roots):
        for i in range(8):
            loop.add(bar * 4 + i / 2, 0.5 if i in (0, 3, 6) else 0.34, instrument("bass", root - (12 if i in (0, 3, 6) else 0), 0.2))
        for k in (12, 13 if bar % 4 == 2 else 15, 18 if bar % 4 == 3 else 19):
            loop.add(bar * 4, 0.17, instrument("pad", root + k, 1.8))
        for i in range(4):
            loop.add(bar * 4 + i, 0.6, kit["kick"])
            loop.add(bar * 4 + i + 0.5, 0.22, kit["hat"])
        loop.add(bar * 4 + 1, 0.42, kit["snare"])
        loop.add(bar * 4 + 3, 0.42, kit["snare"])
        if bar % 4 == 3:
            for i in range(4):
                loop.add(bar * 4 + 2 + i / 2, 0.5, kit["tom"])
        for i, k in enumerate((24, 25, 24, 31) if bar % 2 == 0 else (24, 27, 25, 24)):
            loop.add(bar * 4 + i, 0.17, instrument("lead", root + k, 0.35))
    return loop.data


# ----------------------------------------------------------------------
# Danh sách: tên -> (hàm, số bản, độ to). Độ to đo bằng loudness(), nghe càng quan trọng càng to
# ----------------------------------------------------------------------
SOUNDS = {
    "shot_player": (shot_player, 3, 0.15), "shot_tank": (shot_tank, 3, 0.15), "shot_sniper": (shot_sniper, 3, 0.17),
    "shot_homing": (shot_homing, 3, 0.14), "shot_spread": (shot_spread, 3, 0.17), "shot_boss": (shot_boss, 2, 0.19),
    "shot_heavy": (shot_heavy, 3, 0.17), "shot_light": (shot_light, 3, 0.12), "shot_marksman": (shot_marksman, 3, 0.16),
    "shot_blast": (shot_blast, 2, 0.17), "shot_pierce": (shot_pierce, 2, 0.15), "shot_charge": (shot_charge, 2, 0.19),
    "hit_wall": (hit_wall, 3, 0.09), "hit_enemy": (hit_enemy, 3, 0.13), "hurt": (hurt, 3, 0.20),
    "explosion": (explosion, 3, 0.19), "boss_explosion": (boss_explosion, 1, 0.24),
    "ram": (ram, 1, 0.16), "ram_hit": (ram_hit, 3, 0.19), "armor_on": (armor_on, 1, 0.15), "repair": (repair, 1, 0.13),
    "stealth": (stealth, 1, 0.13), "rapid": (rapid, 1, 0.14), "mine_place": (mine_place, 2, 0.13), "leap": (leap, 2, 0.14),
    "trap": (trap, 1, 0.14), "charge": (charge, 1, 0.12),
    "dash": (dash, 2, 0.13), "shield_on": (shield_on, 1, 0.14), "shield_block": (shield_block, 3, 0.15),
    "pickup_hp": (pickup_hp, 1, 0.15), "pickup_mp": (pickup_mp, 1, 0.15), "pickup_star": (pickup_star, 1, 0.16),
    "no_energy": (no_energy, 1, 0.13),
    "sniper_aim": (sniper_aim, 1, 0.15), "kamikaze_beep": (kamikaze_beep, 1, 0.15), "heartbeat": (heartbeat, 1, 0.08),
    "boss_appear": (boss_appear, 1, 0.21), "boss_charge": (boss_charge, 1, 0.18),
    "ui_hover": (ui_hover, 1, 0.05), "ui_click": (ui_click, 1, 0.10), "count_tick": (count_tick, 1, 0.13),
    "count_go": (count_go, 1, 0.15), "wave_clear": (wave_clear, 1, 0.16), "victory": (victory, 1, 0.18), "defeat": (defeat, 1, 0.18),
    "music_menu": (music_menu, 1, 0.12), "music_battle": (music_battle, 1, 0.12), "music_boss": (music_boss, 1, 0.13),
}
PITCHES = {1: (1.0,), 2: (0.96, 1.04), 3: (0.94, 1.0, 1.07)}


def loudness(sound):
    """Độ to cảm nhận gần đúng: mức hiệu dụng của đoạn 100 ms to nhất, đã bớt tiếng trầm vì tai nghe kém ở đó."""
    keep, slow, energy = 1 - math.exp(-TAU * 200 / RATE), 0.0, []
    for value in sound:
        slow += keep * (value - slow)
        energy.append((value - slow) ** 2)
    size = RATE // 10
    return math.sqrt(max(sum(energy[i:i + size]) for i in range(0, len(energy), size // 2)) / size)


def limit(sound):
    """Ép mềm phần vượt nửa PEAK nên không bao giờ quá PEAK, không cắt cụt."""
    knee = PEAK / 2
    return [v if abs(v) <= knee else math.copysign(knee + knee * math.tanh((abs(v) - knee) / knee), v) for v in sound]


def master(sound, target):
    gain = 1.0
    for _ in range(6): # Ép đỉnh làm nhỏ đi một chút nên phải bù vài vòng
        gain *= target / loudness(limit([v * gain for v in sound]))
    return limit([v * gain for v in sound])


def write(path, sound):
    data = array.array("h", (round(v * 32767) for v in sound))
    if sys.byteorder == "big":
        data.byteswap()
    with wave.open(path, "wb") as file:
        file.setnchannels(1)
        file.setsampwidth(2)
        file.setframerate(RATE)
        file.writeframes(data.tobytes())


def read(path):
    with wave.open(path, "rb") as file:
        assert (file.getnchannels(), file.getsampwidth(), file.getframerate()) == (1, 2, RATE), path
        data = array.array("h", file.readframes(file.getnframes()))
    if sys.byteorder == "big":
        data.byteswap()
    return [v / 32768 for v in data]


def make(job):
    name, version = job
    build, versions, target = SOUNDS[name]
    sound = master(build(random.Random(f"{name} {version}"), PITCHES[versions][version]), target)
    file_name = f"{name}_{version + 1}.wav" if versions > 1 else f"{name}.wav"
    write(os.path.join(FOLDER, file_name), sound)
    return file_name, len(sound) / RATE, max(map(abs, sound)), loudness(sound)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    os.makedirs(FOLDER, exist_ok=True)
    names = sys.argv[1:] or list(SOUNDS)
    jobs = [(name, version) for name in names for version in range(SOUNDS[name][1])]
    with ProcessPoolExecutor(max_workers=max(1, (os.cpu_count() or 2) // 2)) as pool:
        for file_name, seconds, peak, level in pool.map(make, jobs):
            print(f"{file_name:22} {seconds:5.2f} giây  đỉnh {peak:.2f}  độ to {level:.3f}")


if __name__ == "__main__":
    main()
