import random
from datetime import date, timedelta

import pytest
from sqlalchemy import select

from app.db import Base, make_engine, make_sessionmaker
from app.game import achievements, engine, items, packs, rules
from app.models import AchievementState, Item, Pack

from .test_engine import D0, FixedRng, add_goal


@pytest.fixture
def db():
    eng = make_engine("sqlite://")
    Base.metadata.create_all(eng)
    with make_sessionmaker(eng)() as session:
        yield session


@pytest.fixture
def player(db):
    """A player past the new-player protection, on standard difficulty, so penalties apply."""
    p = engine.create_player(db, "Tester", "one_handed", D0)
    p.difficulty = "standard"
    p.created_day = D0 - timedelta(days=rules.GRACE_DAYS)
    db.commit()
    return p


def sealed(db, kind=None):
    q = select(Pack).where(Pack.opened.is_(False))
    if kind:
        q = q.where(Pack.kind == kind)
    return db.scalars(q).all()


def give_item(db, slot, main, affixes, rarity="SR", equipped=None):
    it = Item(slot=slot, base=items.BASES[slot][0], rarity=rarity, name="测试装备", main=main, affixes=affixes,
              score=1, seed=1, origin={}, equipped=equipped, favorite=False)
    db.add(it)
    db.flush()
    return it


def test_starter_pack(db, player):
    assert [p.source for p in sealed(db)] == ["初入艾恩葛朗特"]


def test_basic_pack_every_five_checkins_and_undo(db, player):
    goals = [add_goal(db, f"T{i}", kind="todo") for i in range(5)]
    for g in goals[:4]:
        engine.check_in(db, player, g, D0, rng=FixedRng())
    assert player.pack_progress == 4 and len(sealed(db, "basic")) == 1
    effects = engine.check_in(db, player, goals[4], D0, rng=FixedRng())
    assert any(e["type"] == "pack" and e["kind"] == "basic" for e in effects)
    assert player.pack_progress == 0 and len(sealed(db, "basic")) == 2
    engine.undo_check_in(db, player, goals[4], D0)
    assert player.pack_progress == 4 and len(sealed(db, "basic")) == 1


def test_full_clear_pack_and_coins(db, player):
    g = add_goal(db, "A", difficulty=3)
    engine.check_in(db, player, g, D0, rng=FixedRng())
    assert player.coins == rules.COINS_BY_DIFFICULTY[3] + rules.FULL_CLEAR_COINS
    assert len(sealed(db, "fullclear")) == 1
    engine.undo_check_in(db, player, g, D0)
    assert player.coins == 0 and len(sealed(db, "fullclear")) == 0


def test_open_pack_guarantee_and_pity(db, player):
    rng = random.Random(7)
    boss = packs.grant(db, "boss", D0, 1, "test")
    made, _ = engine.open_pack(db, player, boss, D0, rng)
    assert len(made) == 5 and max(items.rarity_index(i.rarity) for i in made) >= 2
    assert all(i.origin["pack"] == "领主秘匣" for i in made)
    with pytest.raises(engine.GameError):
        engine.open_pack(db, player, boss, D0, rng)
    player.pity = packs.PITY - 1
    p = packs.grant(db, "basic", D0, 1, "test")
    made, _ = engine.open_pack(db, player, p, D0, rng)
    assert items.rarity_index(made[0].rarity) >= 3 and player.pity == 0


def test_generated_items_are_sane():
    rng = random.Random(1)
    for r in items.RARITIES:
        for _ in range(200):
            it = items.generate(rng, r)
            lo, hi = items.AFFIX_COUNT[r]
            assert lo <= len(it["affixes"]) <= hi
            assert it["score"] > 0 and it["name"]
            keys = [a["key"] if a["key"] != "attr_exp" else f"attr_exp:{a['attr']}" for a in it["affixes"]]
            assert len(keys) == len(set(keys))


def test_equipment_bonuses_apply_and_cap(db, player):
    give_item(db, "accessory", {"key": "exp_pct", "value": 10}, [{"key": "attr_exp", "attr": "INT", "value": 15, "rarity": "SSR"}],
              equipped="acc1")
    g = add_goal(db, "读书", kind="todo", attribute="INT")
    effects = engine.check_in(db, player, g, D0, rng=FixedRng())
    assert next(e for e in effects if e["type"] == "exp")["amount"] == round(20 * 1.25)
    many = [give_item(db, "accessory", {"key": "exp_pct", "value": 20}, []) for _ in(range(3))]
    b = items.bonuses(many)
    assert b["exp_pct"] == items.CAPS["exp_pct"]


def test_max_hp_and_unequip_clamps(db, player):
    armor = give_item(db, "armor", {"key": "max_hp", "value": 20}, [], equipped="armor")
    g = add_goal(db, "A", kind="todo")
    engine.check_in(db, player, g, D0, rng=FixedRng())
    assert engine.max_hp(items.current_bonuses(db)) == 120
    player.hp = 115
    engine.unequip(db, player, armor)
    assert player.hp == 100


def test_guard_crystal_once_per_week(db, player):
    give_item(db, "armor", {"key": "max_hp", "value": 1}, [{"key": "guard", "value": 1, "rarity": "SSR"}], equipped="armor")
    add_goal(db, "A", created=D0 - timedelta(days=3))
    engine.settle(db, player, D0 + timedelta(days=2))  # settles D0 (Tue) and Wed: one absorbed, one hits
    assert player.hp == 100 - 10
    assert player.guard_week == engine.week_start(D0)


def test_miss_reduce(db, player):
    give_item(db, "armor", {"key": "max_hp", "value": 1}, [{"key": "miss_reduce", "value": 3, "rarity": "UR"}], equipped="armor")
    add_goal(db, "A", created=D0 - timedelta(days=3))
    engine.settle(db, player, D0 + timedelta(days=1))
    assert player.hp == 100 - 7


def test_feather_keeps_exp_on_fall(db, player):
    give_item(db, "accessory", {"key": "exp_pct", "value": 1}, [{"key": "feather", "value": 1, "rarity": "SSR"}], equipped="acc1")
    add_goal(db, "A", created=D0 - timedelta(days=1))
    player.total_exp = rules.level_floor_exp(3) + 100
    player.hp = 5
    engine.settle(db, player, D0 + timedelta(days=1))
    assert player.deaths == 1 and player.total_exp == rules.level_floor_exp(3) + 100


def test_achievement_claim(db, player):
    g = add_goal(db, "A", kind="todo")
    effects = engine.check_in(db, player, g, D0, rng=FixedRng())
    assert any(e["type"] == "achievement" and e["name"] == "初出起始镇" for e in effects)
    coins = player.coins
    out = achievements.claim(db, player, "checkin_1", D0)
    assert player.coins == coins + 50
    assert {e["type"] for e in out} == {"coins", "pack", "title"}
    with pytest.raises(ValueError):
        achievements.claim(db, player, "checkin_1", D0)
    with pytest.raises(ValueError):
        achievements.claim(db, player, "checkin_1000", D0)


def test_salvage_rules(db, player):
    fav = give_item(db, "accessory", {"key": "exp_pct", "value": 1}, [], rarity="R")
    fav.favorite = True
    plain = give_item(db, "accessory", {"key": "exp_pct", "value": 1}, [], rarity="SR")
    with pytest.raises(engine.GameError):
        engine.salvage(db, player, [fav], D0)
    coins, _ = engine.salvage(db, player, [plain], D0)
    assert coins == items.SALVAGE_COINS["SR"] and player.coins == coins
    assert player.stats["salvaged"] == 1


def test_perfect_week_counter(db, player):
    monday = date(2026, 12, 7)
    g = add_goal(db, "A", created=monday - timedelta(days=1))
    player.last_settled_day = monday - timedelta(days=1)
    for i in range(7):
        engine.check_in(db, player, g, monday + timedelta(days=i), rng=FixedRng())
    engine.settle(db, player, monday + timedelta(days=7))
    assert player.stats["perfect_weeks"] == 1
    assert db.get(AchievementState, "week_1") is not None
