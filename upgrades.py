"""Các nâng cấp giữa hai đợt của chế độ vô tận, đọc từ UPGRADES trong settings.py: loại nào, chia thẻ ra sao.

Tác dụng lên xe nằm ở Tank.add_upgrade() trong tank.py. Thẻ và danh sách trên màn hình nằm ở upgrade_cards.py.
"""
from dataclasses import dataclass
from settings import *


@dataclass(frozen=True)
class Upgrade:
    id: str
    name: str
    tier: str       # Một bậc trong UPGRADE_TIERS
    icon: str
    step: float     # Tác dụng của mỗi lần chọn
    limit: int      # Cộng dồn nhiều nhất mấy lần. 0: chọn bao nhiêu cũng được và không được ghi lại
    text: str

    @property
    def color(self):
        return UPGRADE_TIERS[self.tier]["color"]


def _read(upgrade_id, data):
    return Upgrade(**{**data, "id": upgrade_id, "text": data["text"].format(step=data["step"])})


UPGRADE_TYPES = {upgrade_id: _read(upgrade_id, data) for upgrade_id, data in UPGRADES.items()}
REPAIR = _read("repair", UPGRADE_REPAIR)


def deal_cards(owned, rng):
    """Các thẻ khác nhau cho người chơi chọn. owned: nâng cấp -> đã chọn mấy lần.

    Chọn bậc hiếm trước rồi mới chọn nâng cấp trong bậc, nên bậc có ít loại không vì thế mà ra ít hơn.
    Không còn đủ nâng cấp thì thêm một thẻ hồi máu.
    """
    left = [kind for kind in UPGRADE_TYPES.values() if owned.get(kind.id, 0) < kind.limit]
    cards = []
    while left and len(cards) < UPGRADE_CARDS:
        tiers = [tier for tier in UPGRADE_TIERS if any(kind.tier == tier for kind in left)]
        tier = rng.choices(tiers, [UPGRADE_TIERS[name]["weight"] for name in tiers])[0]
        card = rng.choice([kind for kind in left if kind.tier == tier])
        left.remove(card)
        cards.append(card)
    return cards if len(cards) == UPGRADE_CARDS else cards + [REPAIR]
