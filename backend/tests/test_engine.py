import random
from datetime import date, datetime, timedelta, timezone

import pytest
from sqlalchemy import select

from app.db import Base, make_engine, make_sessionmaker
from app.game import engine, rules
from app.models import AchievementState, DayRecord, Event, Goal, Title

D0 = date(2026, 12, 1)  # a Tuesday


class FixedRng:
    """random() never crits; uniform() returns the midpoint."""

    def random(self):
        return 0.99

    def uniform(self, a, b):
        return (a + b) / 2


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


def add_goal(db, name, kind="daily", difficulty=2, attribute="INT", created=D0, **kw):
    g = Goal(name=name, kind=kind, difficulty=difficulty, attribute=attribute, created_day=created,
             proficiency=0, done=False, sort=0, description="", **kw)
    db.add(g)
    db.commit()
    return g


def test_level_curve():
    assert rules.level_info(0) == (1, 0, 100)
    assert rules.level_info(99)[0] == 1
    assert rules.level_info(100) == (2, 0, rules.exp_to_next(2))
    assert rules.level_floor_exp(3) == 100 + rules.exp_to_next(2)


def test_game_day_uses_day_start_hour(player):
    # 02:00 Singapore time on Dec 3 still counts as Dec 2 with a 04:00 day start.
    now = datetime(2026, 12, 2, 18, 0, tzinfo=timezone.utc)
    assert engine.game_day(player, now) == date(2026, 12, 2)
    now = datetime(2026, 12, 2, 21, 0, tzinfo=timezone.utc)  # 05:00 SGT
    assert engine.game_day(player, now) == date(2026, 12, 3)


def test_check_in_grants_rewards_once(db, player):
    g = add_goal(db, "早起", attribute="AGI")
    effects = engine.check_in(db, player, g, D0, "6:30 起床", rng=FixedRng())
    db.commit()
    assert player.total_exp == 20 + rules.FULL_CLEAR_EXP  # only daily -> full clear too
    assert g.proficiency == 10
    assert player.attr_agi == 2
    assert player.exploration == 2.0
    types = [e["type"] for e in effects]
    assert "exp" in types and "explore" in types and "fullclear" in types
    with pytest.raises(engine.GameError):
        engine.check_in(db, player, g, D0, rng=FixedRng())


def test_full_clear_and_undo(db, player):
    a, b = add_goal(db, "A"), add_goal(db, "B")
    engine.check_in(db, player, a, D0, rng=FixedRng())
    assert not db.get(DayRecord, D0) or not db.get(DayRecord, D0).full_clear
    player.hp = 80
    engine.check_in(db, player, b, D0, rng=FixedRng())
    db.commit()
    rec = db.get(DayRecord, D0)
    assert rec.full_clear and player.hp == 80 + rules.CHECKIN_HP + rules.FULL_CLEAR_HP
    exp_before = player.total_exp
    engine.undo_check_in(db, player, b, D0)
    db.commit()
    assert not rec.full_clear
    assert player.hp == 80
    assert player.total_exp == exp_before - 20 - rules.FULL_CLEAR_EXP
    assert b.proficiency == 0 and b.last_done_day is None
    assert player.exploration == 2.0


def test_settlement_penalizes_misses_with_cap(db, player):
    goals = [add_goal(db, f"G{i}", created=D0) for i in range(5)]
    engine.settle(db, player, D0 + timedelta(days=1))  # settles D0: goals created that day are not penalized
    assert player.hp == 100
    engine.settle(db, player, D0 + timedelta(days=2))  # settles D0+1: 5 misses, capped at 30
    db.commit()
    assert player.hp == 70
    assert db.get(DayRecord, D0 + timedelta(days=1)).missed == 5
    notices = db.scalars(select(Event).where(Event.notice.is_(True))).all()
    assert any("未达成 5 项日常委托" in n.text for n in notices)
    assert all(g.proficiency == 0 for g in goals)


def test_settlement_is_idempotent(db, player):
    add_goal(db, "A", created=D0 - timedelta(days=5))
    engine.settle(db, player, D0 + timedelta(days=2))
    hp = player.hp
    engine.settle(db, player, D0 + timedelta(days=2))
    assert player.hp == hp


def test_fall_and_revive(db, player):
    g = add_goal(db, "A", created=D0 - timedelta(days=1))
    player.total_exp = rules.level_floor_exp(3) + 100
    player.hp = 5
    engine.settle(db, player, D0 + timedelta(days=1))
    db.commit()
    assert player.hp == rules.REVIVE_HP
    assert player.deaths == 1
    assert player.revive_quest == 0
    level, _, _ = rules.level_info(player.total_exp)
    assert level == 3  # never drops a level
    # Three full-clear days complete the revive quest.
    for i in range(1, 4):
        day = D0 + timedelta(days=i)
        engine.check_in(db, player, g, day, rng=FixedRng())
        engine.settle(db, player, day + timedelta(days=1))
    db.commit()
    assert player.revive_quest == -1
    assert player.hp == rules.MAX_HP
    assert player.stats["revives"] == 1
    assert db.get(AchievementState, "revive_1") is not None


def test_only_one_fall_per_settlement_run(db, player):
    for i in range(3):
        add_goal(db, f"G{i}", created=D0 - timedelta(days=1))
    player.hp = 10
    engine.settle(db, player, D0 + timedelta(days=30))
    assert player.deaths == 1
    assert player.hp >= 1


def test_weekly_shortfall_on_sunday(db, player):
    monday = date(2026, 12, 7)
    g = add_goal(db, "健身", kind="weekly", weekly_target=3, created=monday - timedelta(days=1))
    player.last_settled_day = monday - timedelta(days=1)
    engine.check_in(db, player, g, monday, rng=FixedRng())
    engine.settle(db, player, monday + timedelta(days=7))  # settles through Sunday
    assert player.hp == 100 - 2 * 10


def test_proficiency_decays_after_a_long_break(db, player):
    g = add_goal(db, "A", created=D0 - timedelta(days=1))
    g.proficiency = 100
    g.last_done_day = D0
    engine.settle(db, player, D0 + timedelta(days=10))  # settles D0..D0+9
    # Idle 7 days on D0+7, 8 on D0+8, 9 on D0+9 -> three decays.
    assert g.proficiency == 100 - 3 * rules.DECAY_PER_DAY


def test_boss_appears_and_is_defeated(db, player):
    g = add_goal(db, "苦练", difficulty=3)
    player.exploration = 48.0
    mid_effects = engine.check_in(db, player, g, D0 - timedelta(days=1), rng=FixedRng())
    assert any(e["type"] == "story" and e["key"] == "f1_mid" for e in mid_effects)

    player.exploration = 99.0
    effects = engine.check_in(db, player, g, D0, rng=FixedRng())
    assert any(e["type"] == "boss_appear" for e in effects)
    assert any(e["type"] == "story" and e["key"] == "f1_gate" for e in effects)
    assert player.boss_hp == rules.boss_max_hp(1)
    # Undoing the check-in that opened the room closes it again.
    engine.undo_check_in(db, player, g, D0)
    assert player.boss_hp is None and player.exploration == 99.0

    engine.check_in(db, player, g, D0, rng=FixedRng())
    player.boss_hp = 100
    g2 = add_goal(db, "收尾", kind="todo")
    effects = engine.check_in(db, player, g2, D0, rng=FixedRng())
    assert any(e["type"] == "boss_defeated" for e in effects)
    assert any(e["type"] == "story" and e["key"] == "f1_clear" for e in effects)
    assert player.floor == 2 and player.boss_hp is None and player.exploration == 0
    floor1_title = db.get(Title, "floor_1")
    assert floor1_title is not None and floor1_title.name == "破晓者"


def test_skill_tier_unlock(db, player):
    g = add_goal(db, "阅读")
    g.proficiency = 90
    effects = engine.check_in(db, player, g, D0, rng=FixedRng())
    skill = [e for e in effects if e["type"] == "skill"]
    assert skill and skill[0]["move"] == "斜斩"


def test_todo_completion(db, player):
    t = add_goal(db, "交报告", kind="todo")
    engine.check_in(db, player, t, D0, rng=FixedRng())
    assert t.done and t.proficiency == 0
    with pytest.raises(engine.GameError):
        engine.check_in(db, player, t, D0 + timedelta(days=1), rng=FixedRng())
    engine.undo_check_in(db, player, t, D0)
    assert not t.done


def test_archived_goals_are_not_penalized(db, player):
    g = add_goal(db, "A", created=D0 - timedelta(days=3))
    g.archived_day = D0
    engine.settle(db, player, D0 + timedelta(days=3))
    assert player.hp == 100


def test_new_player_starts_gentle_and_protected(db):
    p = engine.create_player(db, "Newbie", "one_handed", D0)
    add_goal(db, "A", created=D0 - timedelta(days=1))
    db.commit()
    assert p.difficulty == "gentle"
    engine.settle(db, p, D0 + timedelta(days=rules.GRACE_DAYS))  # every settled day is inside the protection
    db.commit()
    assert p.hp == rules.MAX_HP and p.deaths == 0
    assert db.get(DayRecord, D0).missed == 1 and db.get(DayRecord, D0).hp_loss == 0
    notices = db.scalars(select(Event).where(Event.notice.is_(True))).all()
    assert any("前线适应期" in n.text for n in notices)
    engine.settle(db, p, D0 + timedelta(days=rules.GRACE_DAYS + 1))  # first day after the protection
    db.commit()
    assert p.hp == rules.MAX_HP - rules.DIFFICULTY_PRESETS["gentle"]["miss_hp"]


def test_check_in_heals_and_undo_takes_it_back(db, player):
    a, b = add_goal(db, "A"), add_goal(db, "B")
    player.hp = 50
    effects = engine.check_in(db, player, a, D0, rng=FixedRng())
    assert player.hp == 50 + rules.CHECKIN_HP
    assert {"type": "hp", "amount": rules.CHECKIN_HP} in effects
    engine.undo_check_in(db, player, a, D0)
    assert player.hp == 50
    player.hp = rules.MAX_HP  # already full: nothing to heal
    effects = engine.check_in(db, player, b, D0, rng=FixedRng())
    assert player.hp == rules.MAX_HP and not any(e["type"] == "hp" for e in effects)
