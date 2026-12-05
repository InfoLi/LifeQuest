"""Small helpers shared by the engine, packs and achievements."""

from datetime import date

from sqlalchemy.orm import Session

from ..models import Event, Player, Title


def add_event(db: Session, day: date, kind: str, text: str, data: dict | None = None, notice: bool = False) -> Event:
    ev = Event(day=day, kind=kind, text=text, data=data or {}, notice=notice, seen=not notice)
    db.add(ev)
    return ev


def unlock_title(db: Session, key: str, name: str, desc: str, day: date, effects: list | None = None) -> None:
    if db.get(Title, key) is not None:
        return
    db.add(Title(key=key, name=name, desc=desc, unlocked_day=day))
    add_event(db, day, "title", f"获得称号【{name}】：{desc}", {"name": name})
    if effects is not None:
        effects.append({"type": "title", "name": name, "desc": desc})


def bump(player: Player, key: str, n: int = 1) -> None:
    """Increment a counter in player.stats (reassigned so SQLAlchemy sees the change)."""
    stats = dict(player.stats or {})
    stats[key] = stats.get(key, 0) + n
    player.stats = stats


def stat_max(player: Player, key: str, value: int) -> None:
    stats = dict(player.stats or {})
    if value > stats.get(key, 0):
        stats[key] = value
        player.stats = stats
