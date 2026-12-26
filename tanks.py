"""Các loại tank của người chơi, đọc từ TANKS trong settings.py. HUD, menu và phím bấm đều lấy thông tin ở đây."""
from dataclasses import dataclass
from settings import *

SLOT_LABELS = {"SPACE": "SPACE", "E": "E", "Q": "Q", "RMB": "CH.PHẢI"}


@dataclass(frozen=True)
class Skill:
    slot: str       # Phím bấm
    skill: str      # Tên trong Command, cũng là tên kỹ năng viết trong tank.py
    label: str
    icon: str
    color: tuple
    cost: int
    cooldown: int
    text: str       # Một câu giải thích
    charges: int = 1 # Trữ được mấy lần dùng

    @property
    def name(self):
        return self.skill

    @property
    def key(self):
        return SLOT_LABELS[self.slot]

    def get_remaining(self, player):
        """Số mili giây còn phải chờ hồi chiêu."""
        return player.get_remaining(self.skill)

    def get_cooldown(self, player):
        return player.get_cooldown(self.skill)

    def has_energy(self, player):
        return player.mp >= player.get_cost(self.skill)


@dataclass(frozen=True)
class TankType:
    id: str
    name: str
    level: str      # Nhãn trong TANK_LEVELS
    description: str
    hp: int
    speed: float
    damage: int
    cooldown: int
    bullet_speed: float
    body: str
    ramp: tuple
    zoom: float
    mount: float
    plates: bool
    shot_sound: str
    skills: tuple

    def get_slots(self):
        """Phím -> tên kỹ năng."""
        return {skill.slot: skill.skill for skill in self.skills}


TANK_TYPES = {tank_id: TankType(**{**data, "id": tank_id, "skills": tuple(Skill(**skill) for skill in data["skills"])})
              for tank_id, data in TANKS.items()}
