"""Âm thanh. Game chỉ báo sự kiện (shot, explosion, hurt...) giống như với fx.py; tank, AI và đạn không biết gì về lớp này.

Kênh chia thành bốn nhóm riêng: nhạc, cảnh báo, giao diện và tiếng thường. Nhờ vậy lúc đông đạn, tiếng
bắn không bao giờ giành mất chỗ của tiếng cảnh báo. Chưa gọi open() hoặc máy không có loa thì mọi hàm
vẫn gọi được, chỉ là không có tiếng.

Địch đang nấp trong bụi không được lộ vị trí qua tai: xem locate_tank() và update_warnings().
"""
import math
import os
import random
from dataclasses import dataclass
import pygame
from bullet import BlastBullet, ChargeBullet, HomingBullet, PierceBullet
from game_clock import game_clock
from settings import *

SOUND_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sounds")
MUSIC, ALERT, UI, EFFECT = "music", "alert", "ui", "effect"
CHANNELS = {MUSIC: range(0, 2), ALERT: range(2, 8), UI: range(8, 11), EFFECT: range(11, 28)}
CENTER = (1.0, 1.0) # Nghe đều hai tai


@dataclass(frozen=True)
class Kind:
    group: str
    limit: int          # Số tiếng loại này được kêu cùng lúc
    gap: int = 0        # Hai tiếng liền nhau cách ít nhất chừng này ms


KINDS = {
    "shot_player": Kind(EFFECT, 3), "shot_tank": Kind(EFFECT, 4, 30), "shot_sniper": Kind(EFFECT, 2), "shot_homing": Kind(EFFECT, 2),
    "shot_spread": Kind(EFFECT, 2), "shot_boss": Kind(EFFECT, 2), "hit_wall": Kind(EFFECT, 3, 40), "hit_enemy": Kind(EFFECT, 3, 30),
    "hurt": Kind(EFFECT, 2, 60), "explosion": Kind(EFFECT, 4, 40), "boss_explosion": Kind(EFFECT, 1), "dash": Kind(EFFECT, 1),
    "shield_on": Kind(EFFECT, 1), "shield_block": Kind(EFFECT, 3, 40), "pickup_hp": Kind(EFFECT, 1), "pickup_mp": Kind(EFFECT, 1),
    "pickup_star": Kind(EFFECT, 1), "no_energy": Kind(EFFECT, 1, 300),
    "shot_heavy": Kind(EFFECT, 3), "shot_light": Kind(EFFECT, 4), "shot_marksman": Kind(EFFECT, 3), "shot_blast": Kind(EFFECT, 2),
    "shot_pierce": Kind(EFFECT, 2), "shot_charge": Kind(EFFECT, 2), "ram": Kind(EFFECT, 1), "ram_hit": Kind(EFFECT, 2, 60), "armor_on": Kind(EFFECT, 1),
    "repair": Kind(EFFECT, 1), "stealth": Kind(EFFECT, 1), "rapid": Kind(EFFECT, 1), "mine_place": Kind(EFFECT, 1), "leap": Kind(EFFECT, 1),
    "trap": Kind(EFFECT, 1), "charge": Kind(EFFECT, 1),
    "sniper_aim": Kind(ALERT, 2), "kamikaze_beep": Kind(ALERT, 1), "heartbeat": Kind(ALERT, 1), "boss_appear": Kind(ALERT, 1), "boss_charge": Kind(ALERT, 1),
    "ui_hover": Kind(UI, 1, 40), "ui_click": Kind(UI, 1), "count_tick": Kind(UI, 1), "count_go": Kind(UI, 1), "wave_clear": Kind(UI, 1),
    "victory": Kind(UI, 1), "defeat": Kind(UI, 1),
}
TRACKS = ("music_menu", "music_battle", "music_boss")
# Kỹ năng bắn ra đạn thì tiếng nằm ở viên đạn, xem player_shot()
SKILL_SOUNDS = {"dash": "dash", "dash2": "dash", "shield": "shield_on", "ram": "ram", "armor": "armor_on", "repair": "repair", "stealth": "stealth",
                "rapid": "rapid", "mine": "mine_place", "leap": "leap", "trap": "trap", "charge": "charge"}
BULLET_SOUNDS = {HomingBullet: "shot_homing", BlastBullet: "shot_blast", PierceBullet: "shot_pierce", ChargeBullet: "shot_charge"}
SHOTS = {"tank": "shot_tank", "sniper": "shot_sniper", "boss": "shot_boss"}
CHARGES = {"sniper": "sniper_aim", "boss": "boss_charge"}


def locate(x, y, listener):
    """Độ to ở tai trái và tai phải của tiếng phát ra tại (x, y): xa thì nhỏ, lệch bên nào nghe rõ bên đó."""
    dx, distance = x - listener.x, math.hypot(x - listener.x, y - listener.y)
    if distance >= HEARING_RANGE:
        return (0.0, 0.0)
    fade = max(0.0, distance - FULL_VOLUME_RANGE) / (HEARING_RANGE - FULL_VOLUME_RANGE)
    gain = (1 - fade) ** 2
    pan = max(-MAX_PAN, min(MAX_PAN, dx / PAN_RANGE))
    return (gain * min(1.0, 1 - pan), gain * min(1.0, 1 + pan))


def locate_tank(tank, listener):
    """Như locate, nhưng địch đang nấp thì luôn ở giữa và cùng độ to: biết là có, không biết ở đâu."""
    return CENTER if tank.is_concealed() else locate(tank.x, tank.y, listener)


class Audio:
    def __init__(self, storage, folder=SOUND_FOLDER):
        self.storage = storage          # Nơi giữ âm lượng và trạng thái tắt tiếng
        self.folder = folder
        self.sounds = {}                # tên -> các bản, rỗng khi không có loa
        self.rng = random.Random()      # Riêng, không làm lệch chuỗi ngẫu nhiên của ván đấu
        self.time = 0
        self.playing = {}               # số kênh -> (tên, độ to, lúc bắt đầu)
        self.last_played = {}
        self.track = None               # Bài nhạc đang muốn phát
        self.decks = {channel: [None, 0.0] for channel in CHANNELS[MUSIC]} # kênh -> [bài, độ to từ 0 tới 1]
        self.duck = 1.0
        self.state = None
        self.clear()

    def clear(self):
        """Ván mới: quên mọi thứ đang theo dõi."""
        self.charging = set()
        self.next_beep = 0
        self.next_heartbeat = 0
        self.last_count = 0
        self.known_boss = None

    # ------------------------------------------------------------------
    # Mở loa, phát tiếng
    # ------------------------------------------------------------------
    def open(self):
        """Mở loa và nạp mọi tiếng. Không có loa hoặc thiếu file thì game vẫn chạy, chỉ im lặng."""
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(44100, -16, 2, AUDIO_BUFFER, allowedchanges=0)
            pygame.mixer.set_num_channels(CHANNELS[EFFECT].stop)
        except (pygame.error, NotImplementedError) as error:
            print(f"Cảnh báo: Không mở được loa ({error}), game sẽ không có tiếng.")
            return False
        for name in (*KINDS, *TRACKS):
            versions = [self._load(file) for file in (f"{name}.wav", f"{name}_1.wav", f"{name}_2.wav", f"{name}_3.wav")]
            versions = [sound for sound in versions if sound]
            if versions:
                self.sounds[name] = versions
            else:
                print(f"Cảnh báo: Không tìm thấy tiếng {name}.")
        return True

    def _load(self, file):
        path = os.path.join(self.folder, file)
        if not os.path.exists(path):
            return None
        try:
            return pygame.mixer.Sound(path)
        except (pygame.error, OSError):
            print(f"Cảnh báo: File {file} bị hỏng.")
            return None

    def play(self, name, ears=CENTER):
        """Phát một tiếng, ears là độ to ở (tai trái, tai phải)."""
        if self.storage.muted or max(ears) * self.storage.effects_volume < 0.01:
            return
        if self.time - self.last_played.get(name, -math.inf) < KINDS[name].gap:
            return
        if self._start(name, ears):
            self.last_played[name] = self.time

    def _start(self, name, ears):
        if name not in self.sounds:
            return False
        channel = self._pick_channel(name, max(ears))
        if channel is None:
            return False
        volume = self.storage.effects_volume
        speaker = pygame.mixer.Channel(channel)
        speaker.play(self.rng.choice(self.sounds[name]))
        speaker.set_volume(ears[0] * volume, ears[1] * volume)
        self.playing[channel] = (name, max(ears), self.time)
        return True

    def _pick_channel(self, name, loudness):
        """Kênh trống trong nhóm. Hết chỗ hoặc quá số lượng thì thay tiếng nhỏ nhất và cũ nhất, trừ khi nó to hơn."""
        kind = KINDS[name]
        busy = [c for c in CHANNELS[kind.group] if pygame.mixer.Channel(c).get_busy()]
        same = [c for c in busy if self.playing[c][0] == name]
        if len(same) < kind.limit:
            free = [c for c in CHANNELS[kind.group] if c not in busy]
            if free:
                return free[0]
            same = busy
        weakest = min(same, key=lambda c: self.playing[c][1:])
        return weakest if self.playing[weakest][1] <= loudness else None

    def _match_channels(self):
        return [pygame.mixer.Channel(c) for group in (ALERT, EFFECT) for c in CHANNELS[group]] if self.sounds else []

    def stop_match(self):
        for channel in self._match_channels():
            channel.stop()

    # ------------------------------------------------------------------
    # Âm lượng
    # ------------------------------------------------------------------
    def toggle_mute(self):
        self.storage.muted = not self.storage.muted
        if self.storage.muted:
            self.stop_match()
        self._apply_music()

    def set_music_volume(self, volume):
        self.storage.music_volume, self.storage.muted = volume, False
        self._apply_music()

    def set_effects_volume(self, volume):
        self.storage.effects_volume, self.storage.muted = volume, False

    # ------------------------------------------------------------------
    # Nhạc
    # ------------------------------------------------------------------
    def choose_track(self, game):
        if game.game_state in MENU_STATES:
            return "music_menu"
        if game.game_state in ("PLAYING", "PAUSED", "COUNTDOWN", "UPGRADE"):
            return "music_boss" if game.get_boss() or game.wreck else "music_battle"
        return None # Hết trận: nhường chỗ cho tiếng thắng hoặc thua

    def update_music(self, game, dt):
        """Bài cũ nhỏ dần trong lúc bài mới to dần. Tạm dừng thì nhạc nhỏ lại."""
        self.track = self.choose_track(game)
        if self.track and all(deck[0] != self.track for deck in self.decks.values()):
            channel = min(self.decks, key=lambda c: self.decks[c][1])
            self.decks[channel] = [self.track, 0.0]
            if self.track in self.sounds:
                pygame.mixer.Channel(channel).play(self.sounds[self.track][0], loops=-1)
        step = dt / MUSIC_FADE_TIME
        for channel, deck in self.decks.items():
            if deck[0] == self.track:
                deck[1] = min(1.0, deck[1] + step)
            elif deck[0]:
                deck[1] = max(0.0, deck[1] - step)
                if deck[1] == 0:
                    deck[0] = None
                    if self.sounds:
                        pygame.mixer.Channel(channel).stop()
        goal = PAUSED_MUSIC_VOLUME if game.game_state in ("PAUSED", "COUNTDOWN", "UPGRADE") else 1.0
        self.duck += max(-dt / 300, min(dt / 300, goal - self.duck))
        self._apply_music()

    def get_music_level(self, channel):
        # Căn bậc hai: giữa chừng hai bài cộng lại vẫn to đều, không bị hụt
        return 0.0 if self.storage.muted else self.storage.music_volume * self.duck * math.sqrt(self.decks[channel][1])

    def _apply_music(self):
        if self.sounds:
            for channel in self.decks:
                pygame.mixer.Channel(channel).set_volume(self.get_music_level(channel))

    # ------------------------------------------------------------------
    # Mỗi khung hình
    # ------------------------------------------------------------------
    def update(self, game, dt):
        self.time += dt
        if game.game_state != self.state:
            self.change_state(self.state, game.game_state)
            self.state = game.game_state
        self.update_music(game, dt)

    def change_state(self, before, after):
        if after == "PAUSED":
            for channel in self._match_channels():
                channel.pause()
        elif before in ("PAUSED", "COUNTDOWN") and after == "PLAYING":
            for channel in self._match_channels():
                channel.unpause()
        elif after == "START_MENU":
            self.stop_match()
        elif after == "VICTORY":
            self.play("victory")
        elif after == "GAME_OVER":
            self.play("defeat")

    def update_warnings(self, game):
        """Các tiếng cảnh báo theo tình hình trận đấu. Game gọi ở cuối mỗi khung hình đang chơi."""
        now, player = game_clock.get_ticks(), game.player

        charging = {enemy for enemy in game.enemies if enemy.locked_angle is not None}
        for enemy in charging - self.charging:
            self.play(CHARGES[enemy.KIND], locate_tank(enemy, player))
        self.charging = charging

        boss = game.get_boss()
        if boss is not None and boss is not self.known_boss:
            self.play("boss_appear")
        self.known_boss = boss

        # Kamikaze nấp trong bụi thì im lặng hẳn: tiếng bíp dồn dần sẽ cho biết nó đang tới gần
        rammers = [enemy for enemy in game.enemies if enemy.RAMS and not enemy.is_concealed()]
        nearest = min(rammers, key=lambda enemy: math.dist((enemy.x, enemy.y), (player.x, player.y)), default=None)
        distance = math.dist((nearest.x, nearest.y), (player.x, player.y)) if nearest else math.inf
        if distance < KAMIKAZE_BEEP_RANGE and player.hp > 0 and now >= self.next_beep:
            self.play("kamikaze_beep", locate(nearest.x, nearest.y, player))
            self.next_beep = now + 110 + 540 * distance / KAMIKAZE_BEEP_RANGE

        if 0 < player.hp < player.max_hp * LOW_HP_RATIO and now >= self.next_heartbeat:
            self.play("heartbeat")
            self.next_heartbeat = now + HEARTBEAT_INTERVAL

        count = game.waves.get_countdown(now)
        if count != self.last_count:
            self.count(count)
        self.last_count = count

    # ------------------------------------------------------------------
    # Sự kiện do Game báo
    # ------------------------------------------------------------------
    def player_shot(self, bullets, normal_sound="shot_player"):
        """bullets: mọi viên người chơi vừa bắn trong một khung hình, có thể gồm nhiều kỹ năng."""
        special = [BULLET_SOUNDS[type(bullet)] for bullet in bullets if type(bullet) in BULLET_SOUNDS]
        for name in special:
            self.play(name)
        normal = len(bullets) - len(special) - sum(bullet.is_extra for bullet in bullets)
        if normal >= 3:
            self.play("shot_spread")
        elif normal:
            self.play(normal_sound)

    def skill_used(self, skill):
        if skill in SKILL_SOUNDS:
            self.play(SKILL_SOUNDS[skill])

    def ram_hit(self, enemy, player):
        self.play("ram_hit", locate_tank(enemy, player))

    def enemy_shot(self, enemy, player):
        self.play(SHOTS[enemy.KIND], locate_tank(enemy, player))

    def wall_hit(self, bullet, player):
        self.play("hit_wall", locate(bullet.x, bullet.y, player))

    def enemy_hit(self, enemy, player):
        if not enemy.is_concealed(): # Giống số sát thương: bắn mò trúng địch đang nấp thì không báo
            self.play("hit_enemy", locate(enemy.x, enemy.y, player))

    def explosion(self, x, y, player, big=False):
        self.play("boss_explosion" if big else "explosion", locate(x, y, player))

    def hurt(self):
        self.play("hurt")

    def blocked(self):
        self.play("shield_block")

    def pickup(self, item_type):
        self.play("pickup_" + item_type.lower())

    def no_energy(self):
        self.play("no_energy")

    def wave_cleared(self):
        self.play("wave_clear")

    def count(self, number):
        """Đếm ngược: ba tiếng tích rồi một tiếng dài khi hết."""
        if number == 0:
            self.play("count_go")
        elif number <= 3:
            self.play("count_tick")

    def click(self):
        self.play("ui_click")

    def hover(self):
        self.play("ui_hover")
