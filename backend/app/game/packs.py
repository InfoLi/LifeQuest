"""Loot coffers (秘匣): earned only through quest completion, unsealed into random equipment."""

from datetime import date, datetime, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..models import Item, Pack, Player
from . import items

BASIC_EVERY = 5  # completions per black-iron coffer
ATTR_EVERY = 10  # completions of one attribute per attribute coffer
PITY = 30  # coffers without SSR+ before one is guaranteed

PACKS = {
    "basic": {"name": "黑铁秘匣", "size": 1, "guarantee": None, "colors": ["#86a9dc", "#3e5f9e"], "icon": "pack"},
    "fullclear": {"name": "全清秘匣", "size": 2, "guarantee": "R", "colors": ["#f3cf7a", "#b07a1e"], "icon": "star"},
    "attr": {"name": "{attr}秘匣", "size": 2, "guarantee": "R", "colors": None, "icon": "spark"},
    "boss": {"name": "领主秘匣", "size": 5, "guarantee": "SR", "colors": ["#8b78f0", "#3d2f8a"], "icon": "skull"},
    "gold": {"name": "黄金圣遗匣", "size": 3, "guarantee": "SSR", "colors": ["#ffe7a1", "#c8963e"], "icon": "crown"},
}
ATTR_COLORS = {
    "STR": ["#ff9aa6", "#c8394d"],
    "AGI": ["#8fe8b4", "#2a9a5c"],
    "INT": ["#8fc8ff", "#2f6fd0"],
    "VIT": ["#ffc98a", "#c9761e"],
    "SPR": ["#c9b0ff", "#6d4bd0"],
}


def pack_info(kind: str, attribute: str | None = None) -> dict:
    spec = PACKS[kind]
    name = spec["name"].format(attr=items.ATTR_NAMES.get(attribute or "", ""))
    colors = ATTR_COLORS.get(attribute or "", ["#9aa7b8", "#5a6578"]) if kind == "attr" else spec["colors"]
    return {"kind": kind, "name": name, "size": spec["size"], "guarantee": spec["guarantee"], "colors": colors, "icon": spec["icon"]}


def grant(db: Session, kind: str, day: date, floor: int, source: str, attribute: str | None = None) -> Pack:
    pack = Pack(kind=kind, attribute=attribute, source=source, day=day, floor=floor, opened=False)
    db.add(pack)
    db.flush()
    return pack


def unopened_count(db: Session) -> int:
    return db.scalar(select(func.count()).select_from(Pack).where(Pack.opened.is_(False)))


def open_pack(db: Session, player: Player, pack: Pack, rng, weapon_pref: str) -> list[Item]:
    if pack.opened:
        raise ValueError("该秘匣已解封")
    info = pack_info(pack.kind, pack.attribute)
    rarities = [items.roll_rarity(rng) for _ in range(info["size"])]
    floor = info["guarantee"]
    if floor and max(items.rarity_index(r) for r in rarities) < items.rarity_index(floor):
        rarities[rng.randrange(len(rarities))] = items.roll_rarity(rng, floor)
    if player.pity + 1 >= PITY and max(items.rarity_index(r) for r in rarities) < 3:
        rarities[rng.randrange(len(rarities))] = items.roll_rarity(rng, "SSR")
    player.pity = 0 if max(items.rarity_index(r) for r in rarities) >= 3 else player.pity + 1

    origin = {"day": pack.day.isoformat(), "floor": pack.floor, "pack": info["name"], "source": pack.source}
    made = []
    for r in rarities:
        fields = items.generate(rng, r, weapon_pref=weapon_pref, attr=pack.attribute)
        item = Item(**fields, origin=origin, favorite=False)
        db.add(item)
        made.append(item)
    pack.opened = True
    pack.opened_at = datetime.now(timezone.utc)
    db.flush()
    return made
