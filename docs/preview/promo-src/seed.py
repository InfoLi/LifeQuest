"""Seed a believable ~3-week-old LifeQuest save for the promo recording."""
import random, sys
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, "/f/LifeQuest/backend")
from sqlalchemy import select
from app.db import Base, make_engine, make_sessionmaker
from app.game import engine, items, rules
from app.models import Goal, Item, Pack, Reward

DATA = Path(sys.argv[1]); DATA.mkdir(parents=True, exist_ok=True)
db_file = DATA / "lifequest.db"
for f in DATA.glob("lifequest.db*"): f.unlink()
eng = make_engine(f"sqlite:///{db_file}"); Base.metadata.create_all(eng)
db = make_sessionmaker(eng)()
rng = random.Random(7)

TODAY = date(2026, 12, 5)
START = TODAY - timedelta(days=24)
p = engine.create_player(db, "晨星", "one_handed", START)

def goal(name, kind, attr, diff=2, **kw):
    g = Goal(name=name, kind=kind, difficulty=diff, attribute=attr, created_day=START, proficiency=0, done=False,
             sort=len(db.scalars(select(Goal)).all()), description="", **kw)
    db.add(g); db.flush(); return g

dailies = [goal("晨跑 20 分钟", "daily", "AGI"), goal("读书 30 页", "daily", "INT"),
           goal("冥想 10 分钟", "daily", "SPR"), goal("喝够 8 杯水", "daily", "VIT", 1)]
avoid = goal("睡前不刷手机", "avoid", "SPR")
weekly = goal("力量训练", "weekly", "STR", 3, weekly_target=3)
for name in ("整理书桌", "预约体检"):
    goal(name, "todo", "VIT", 1)
db.add_all([Reward(name="一杯奶茶", price=300, icon="🧋", description=""),
            Reward(name="周末看场电影", price=1200, icon="🎬", description=""),
            Reward(name="买一款新游戏", price=5000, icon="🎮", description="")])
db.commit()

d = START
while d < TODAY:
    engine.settle(db, p, d)
    for g in dailies + [avoid]:
        if rng.random() < 0.88:
            engine.check_in(db, p, g, d, rng=rng)
    if d.weekday() in (0, 2, 4) and rng.random() < 0.9:
        engine.check_in(db, p, weekly, d, rng=rng)
    db.commit()
    d += timedelta(days=1)
engine.settle(db, p, TODAY)

# open everything earned so far and wear the best gear
for pack in db.scalars(select(Pack).where(Pack.opened.is_(False))).all():
    engine.open_pack(db, p, pack, TODAY, rng=rng)
db.commit()
for slot_type, slots in items.EQUIP_SLOTS.items():
    best = db.scalars(select(Item).where(Item.slot == slot_type).order_by(Item.score.desc())).all()[: len(slots)]
    for it, s in zip(best, slots):
        engine.equip(db, p, it, s, TODAY)
db.commit()

# today: two quests already done, the rest is for the camera
engine.check_in(db, p, avoid, TODAY, rng=rng)
engine.check_in(db, p, dailies[3], TODAY, rng=rng)
p.boss_hp, p.exploration = None, 98.0
p.hp = min(p.hp, 86)
db.commit()
lvl = rules.level_info(p.total_exp)
print(f"floor {p.floor} lvl {lvl[0]} coins {p.coins} hp {p.hp} items {len(db.scalars(select(Item)).all())} "
      f"streak {p.clear_streak} unopened {db.scalars(select(Pack).where(Pack.opened.is_(False))).all()}")
