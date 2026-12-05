from datetime import date, datetime, timezone

from sqlalchemy import JSON, Boolean, Date, DateTime, Float, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from .db import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def iso_utc(dt: datetime | None) -> str | None:
    """SQLite drops tzinfo and hands back naive values that are UTC: label them as UTC for the browser."""
    if dt is None:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.isoformat()


class Player(Base):
    __tablename__ = "player"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(40))
    weapon: Mapped[str] = mapped_column(String(20))  # default weapon type when nothing is equipped
    title_key: Mapped[str | None] = mapped_column(String(60), nullable=True)

    total_exp: Mapped[int] = mapped_column(Integer, default=0)
    hp: Mapped[int] = mapped_column(Integer, default=100)
    coins: Mapped[int] = mapped_column(Integer, default=0)

    floor: Mapped[int] = mapped_column(Integer, default=1)
    exploration: Mapped[float] = mapped_column(Float, default=0.0)  # 0-100 (%)
    boss_hp: Mapped[int | None] = mapped_column(Integer, nullable=True)  # None = boss room closed

    attr_str: Mapped[int] = mapped_column(Integer, default=0)
    attr_agi: Mapped[int] = mapped_column(Integer, default=0)
    attr_int: Mapped[int] = mapped_column(Integer, default=0)
    attr_vit: Mapped[int] = mapped_column(Integer, default=0)
    attr_spr: Mapped[int] = mapped_column(Integer, default=0)

    deaths: Mapped[int] = mapped_column(Integer, default=0)
    revive_quest: Mapped[int] = mapped_column(Integer, default=-1)  # -1 inactive, else full-clear days so far
    clear_streak: Mapped[int] = mapped_column(Integer, default=0)  # settled consecutive full-clear days
    best_clear_streak: Mapped[int] = mapped_column(Integer, default=0)

    pack_progress: Mapped[int] = mapped_column(Integer, default=0)  # check-ins toward the next basic pack
    attr_progress: Mapped[dict] = mapped_column(JSON, default=dict)  # {"STR": n, ...} toward attribute packs
    pity: Mapped[int] = mapped_column(Integer, default=0)  # packs opened since the last SSR+
    guard_week: Mapped[date | None] = mapped_column(Date, nullable=True)  # week the guard crystal last fired
    stats: Mapped[dict] = mapped_column(JSON, default=dict)  # counters for achievements

    difficulty: Mapped[str] = mapped_column(String(20), default="standard")
    day_start_hour: Mapped[int] = mapped_column(Integer, default=4)
    timezone: Mapped[str] = mapped_column(String(64), default="Asia/Singapore")

    created_day: Mapped[date] = mapped_column(Date)
    last_settled_day: Mapped[date] = mapped_column(Date)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Goal(Base):
    __tablename__ = "goal"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(60))
    kind: Mapped[str] = mapped_column(String(10))  # daily | weekly | todo | avoid
    difficulty: Mapped[int] = mapped_column(Integer, default=2)  # 1 easy, 2 normal, 3 hard
    attribute: Mapped[str] = mapped_column(String(3), default="INT")  # STR AGI INT VIT SPR
    weekly_target: Mapped[int | None] = mapped_column(Integer, nullable=True)
    due_day: Mapped[date | None] = mapped_column(Date, nullable=True)
    description: Mapped[str] = mapped_column(Text, default="")

    proficiency: Mapped[int] = mapped_column(Integer, default=0)
    last_done_day: Mapped[date | None] = mapped_column(Date, nullable=True)
    done: Mapped[bool] = mapped_column(Boolean, default=False)  # todos only

    sort: Mapped[int] = mapped_column(Integer, default=0)
    created_day: Mapped[date] = mapped_column(Date)
    archived_day: Mapped[date | None] = mapped_column(Date, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class CheckIn(Base):
    __tablename__ = "checkin"
    __table_args__ = (UniqueConstraint("goal_id", "day"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    goal_id: Mapped[int] = mapped_column(ForeignKey("goal.id", ondelete="CASCADE"), index=True)
    day: Mapped[date] = mapped_column(Date, index=True)
    note: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    # What this check-in granted, so an undo can reverse it exactly.
    exp: Mapped[int] = mapped_column(Integer, default=0)
    prof: Mapped[int] = mapped_column(Integer, default=0)
    attr: Mapped[int] = mapped_column(Integer, default=0)
    coins: Mapped[int] = mapped_column(Integer, default=0)
    hp: Mapped[int] = mapped_column(Integer, default=0)  # HP healed by this check-in
    packs: Mapped[list] = mapped_column(JSON, default=list)  # [{"id": 1, "kind": "basic"}]
    floor_at: Mapped[int] = mapped_column(Integer, default=1)
    exploration: Mapped[float] = mapped_column(Float, default=0.0)
    boss_damage: Mapped[int] = mapped_column(Integer, default=0)
    crit: Mapped[bool] = mapped_column(Boolean, default=False)
    backfill: Mapped[bool] = mapped_column(Boolean, default=False)  # made up the next day (补签)


class DayRecord(Base):
    __tablename__ = "day_record"

    day: Mapped[date] = mapped_column(Date, primary_key=True)
    full_clear: Mapped[bool] = mapped_column(Boolean, default=False)
    bonus_exp: Mapped[int] = mapped_column(Integer, default=0)
    bonus_hp: Mapped[int] = mapped_column(Integer, default=0)
    bonus_coins: Mapped[int] = mapped_column(Integer, default=0)
    pack_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    active: Mapped[int] = mapped_column(Integer, default=0)  # daily goals that counted at settlement
    missed: Mapped[int] = mapped_column(Integer, default=0)
    hp_loss: Mapped[int] = mapped_column(Integer, default=0)
    settled: Mapped[bool] = mapped_column(Boolean, default=False)


class Event(Base):
    """Battle / system log. Notices (death, settlement, ...) are shown once as a popup."""

    __tablename__ = "event"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)
    day: Mapped[date] = mapped_column(Date)
    kind: Mapped[str] = mapped_column(String(20))
    text: Mapped[str] = mapped_column(Text)
    data: Mapped[dict] = mapped_column(JSON, default=dict)
    notice: Mapped[bool] = mapped_column(Boolean, default=False)
    seen: Mapped[bool] = mapped_column(Boolean, default=True)


class Title(Base):
    __tablename__ = "title"

    key: Mapped[str] = mapped_column(String(60), primary_key=True)
    name: Mapped[str] = mapped_column(String(40))
    desc: Mapped[str] = mapped_column(String(120))
    unlocked_day: Mapped[date] = mapped_column(Date)


class Pack(Base):
    __tablename__ = "pack"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    kind: Mapped[str] = mapped_column(String(20))  # basic | fullclear | attr | boss | gold
    attribute: Mapped[str | None] = mapped_column(String(3), nullable=True)
    source: Mapped[str] = mapped_column(String(80), default="")
    day: Mapped[date] = mapped_column(Date)
    floor: Mapped[int] = mapped_column(Integer, default=1)
    opened: Mapped[bool] = mapped_column(Boolean, default=False)
    opened_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Item(Base):
    __tablename__ = "item"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    slot: Mapped[str] = mapped_column(String(10))  # weapon | armor | accessory
    base: Mapped[str] = mapped_column(String(20))  # sprite / base type
    rarity: Mapped[str] = mapped_column(String(3))
    name: Mapped[str] = mapped_column(String(40))
    main: Mapped[dict] = mapped_column(JSON, default=dict)  # {"key": "boss_dmg", "value": 12}
    affixes: Mapped[list] = mapped_column(JSON, default=list)  # [{"key", "value", "rarity", "attr"?}]
    score: Mapped[int] = mapped_column(Integer, default=0)
    seed: Mapped[int] = mapped_column(Integer, default=0)
    origin: Mapped[dict] = mapped_column(JSON, default=dict)  # {"day", "floor", "pack", "source"}
    equipped: Mapped[str | None] = mapped_column(String(10), nullable=True)  # weapon | armor | acc1 | acc2
    favorite: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class AchievementState(Base):
    __tablename__ = "achievement"

    key: Mapped[str] = mapped_column(String(40), primary_key=True)
    achieved_day: Mapped[date] = mapped_column(Date)
    claimed: Mapped[bool] = mapped_column(Boolean, default=False)


class Reward(Base):
    """A real-life reward the player defines and buys with coins."""

    __tablename__ = "reward"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(60))
    price: Mapped[int] = mapped_column(Integer)
    icon: Mapped[str] = mapped_column(String(8), default="🎁")
    description: Mapped[str] = mapped_column(Text, default="")
    archived: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Redemption(Base):
    __tablename__ = "redemption"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    reward_id: Mapped[int | None] = mapped_column(ForeignKey("reward.id", ondelete="SET NULL"), nullable=True)
    name: Mapped[str] = mapped_column(String(60))
    icon: Mapped[str] = mapped_column(String(8), default="🎁")
    price: Mapped[int] = mapped_column(Integer)
    day: Mapped[date] = mapped_column(Date)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
