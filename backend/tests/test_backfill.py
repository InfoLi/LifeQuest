"""补签 (backfill, v1.0.3): check a quest in for yesterday and settle yesterday again."""

from datetime import date, timedelta

import pytest
from sqlalchemy import create_engine, inspect, select, text

from app.db import Base, make_engine, make_sessionmaker, upgrade_schema
from app.game import engine, items, rules
from app.models import CheckIn, DayRecord, Event, Goal

D0 = date(2026, 12, 1)  # a Tuesday
D1 = D0 + timedelta(days=1)
D2 = D0 + timedelta(days=2)


class FixedRng:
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
    """Past the new-player protection, on standard difficulty (10 HP per miss, 30 a day at most).

    Settled up to D0, so settle(db, player, D2) settles D1 alone.
    """
    p = engine.create_player(db, "Tester", "one_handed", D0 - timedelta(days=rules.GRACE_DAYS))
    p.difficulty = "standard"
    p.last_settled_day = D0
    db.commit()
    return p


def add_goal(db, name, kind="daily", created=D0 - timedelta(days=3), **kw):
    g = Goal(name=name, kind=kind, difficulty=2, attribute="INT", created_day=created,
             proficiency=0, done=False, sort=0, description="", **kw)
    db.add(g)
    db.commit()
    return g


def backfill(db, player, goal, today):
    effects = engine.backfill_check_in(db, player, goal, today, rng=FixedRng())
    db.commit()
    return effects


def test_backfill_records_yesterday_and_refunds_hp(db, player):
    a, b = add_goal(db, "A"), add_goal(db, "B")
    engine.check_in(db, player, a, D1, rng=FixedRng())
    engine.settle(db, player, D2)  # settles D1: B missed
    db.commit()
    assert player.hp == 90  # the +2 heal is capped at 100, then -10
    rec = db.get(DayRecord, D1)
    assert rec.missed == 1 and rec.hp_loss == 10 and not rec.full_clear
    exp, coins = player.total_exp, player.coins

    effects = backfill(db, player, b, D2)

    ci = engine.checkin_for(db, b.id, D1)
    assert ci is not None and ci.backfill
    assert b.last_done_day == D1
    assert rec.missed == 0 and rec.hp_loss == 0 and rec.full_clear
    assert player.hp == 100  # 10 refunded (the heal and full-clear HP are capped at max)
    assert player.total_exp == exp + 20 + rules.FULL_CLEAR_EXP
    assert player.coins > coins
    types = [e["type"] for e in effects]
    assert "exp" in types and "fullclear" in types
    assert engine.checkin_for(db, b.id, D2) is None  # nothing recorded for today
    log = db.scalars(select(Event.text).where(Event.kind == "settle", Event.day == D2)).all()
    assert any("重新结算" in t and "退回漏签扣除的 HP 10" in t for t in log)


def test_backfill_mends_the_streak(db, player):
    player.last_settled_day = D0 - timedelta(days=1)
    g = add_goal(db, "A")
    for i in range(3):
        engine.check_in(db, player, g, D0 + timedelta(days=i), rng=FixedRng())
        engine.settle(db, player, D0 + timedelta(days=i + 1))
    db.commit()
    assert player.clear_streak == 3
    d3, d4 = D0 + timedelta(days=3), D0 + timedelta(days=4)
    engine.settle(db, player, d4)  # forgot to tick on d3
    assert player.clear_streak == 0 and player.best_clear_streak == 3

    backfill(db, player, g, d4)
    assert player.clear_streak == 4 and player.best_clear_streak == 4
    # Ticking today as well then shows 5 days running.
    engine.check_in(db, player, g, d4, rng=FixedRng())
    engine.settle(db, player, d4 + timedelta(days=1))
    assert player.clear_streak == 5


def test_streak_skips_days_without_dailies_and_stops_at_a_break(db, player):
    player.last_settled_day = D0 - timedelta(days=1)
    g = add_goal(db, "A", created=D0)
    engine.check_in(db, player, g, D0, rng=FixedRng())  # D0 full clear
    engine.settle(db, player, D1)
    g.archived_day = D1  # no dailies on D1
    engine.settle(db, player, D2)
    g.archived_day = None
    d3 = D0 + timedelta(days=3)
    engine.settle(db, player, d3)  # D2 missed
    db.commit()
    assert player.clear_streak == 0
    backfill(db, player, g, d3)
    assert player.clear_streak == 2  # D0 + D2, D1 had nothing to clear


def test_partial_backfill_refunds_one_miss(db, player):
    a, b, c = add_goal(db, "A"), add_goal(db, "B"), add_goal(db, "C")
    engine.settle(db, player, D2)  # D1: 3 misses -> 30
    db.commit()
    assert player.hp == 70
    backfill(db, player, a, D2)
    rec = db.get(DayRecord, D1)
    assert rec.missed == 2 and rec.hp_loss == 20 and not rec.full_clear
    assert player.hp == 70 + rules.CHECKIN_HP + 10
    assert player.clear_streak == 0


def test_daily_cap_means_no_refund_until_under_it(db, player):
    goals = [add_goal(db, f"G{i}") for i in range(4)]  # 4 misses = 40, capped at 30
    engine.settle(db, player, D2)
    db.commit()
    hp = player.hp
    backfill(db, player, goals[0], D2)  # 3 misses = 30, still the cap
    assert db.get(DayRecord, D1).hp_loss == 30
    assert player.hp == hp + rules.CHECKIN_HP


def test_backfill_rules(db, player):
    old = add_goal(db, "旧")
    new = add_goal(db, "今天新接", created=D2)
    todo = add_goal(db, "待办", kind="todo")
    archived = add_goal(db, "归档", archived_day=D2)
    engine.settle(db, player, D2)
    for g, msg in [(new, "今天才接取"), (todo, "不需要补签"), (archived, "已归档")]:
        with pytest.raises(engine.GameError, match=msg):
            engine.backfill_check_in(db, player, g, D2)
    backfill(db, player, old, D2)
    with pytest.raises(engine.GameError, match="昨天已有"):
        engine.backfill_check_in(db, player, old, D2)
    assert [g.id for g in engine.backfill_candidates(db, player, D2)] == []


def test_new_character_has_nothing_to_backfill(db):
    p = engine.create_player(db, "New", "one_handed", D2)
    g = add_goal(db, "A", created=D2)
    assert engine.backfill_candidates(db, p, D2) == []
    with pytest.raises(engine.GameError, match="今天创建"):
        engine.backfill_check_in(db, p, g, D2)


def test_backfill_leaves_todays_undo_alone(db, player):
    a, b = add_goal(db, "A"), add_goal(db, "B")
    engine.settle(db, player, D2)
    engine.check_in(db, player, a, D2, rng=FixedRng())
    engine.check_in(db, player, b, D2, rng=FixedRng())  # today: full clear
    db.commit()
    backfill(db, player, a, D2)
    assert db.get(DayRecord, D2).full_clear
    engine.undo_check_in(db, player, a, D2)  # undoing today's tick still works
    db.commit()
    assert not db.get(DayRecord, D2).full_clear
    assert engine.checkin_for(db, a.id, D1) is not None  # the backfill stays
    assert a.last_done_day == D1


def test_a_fall_stands(db, player):
    g = add_goal(db, "A")
    player.hp = 5
    engine.settle(db, player, D2)  # D1 missed: falls
    db.commit()
    assert player.deaths == 1 and player.hp == rules.REVIVE_HP and player.revive_quest == 0
    backfill(db, player, g, D2)
    rec = db.get(DayRecord, D1)
    assert rec.full_clear  # the day's work still earns the full-clear reward
    assert player.deaths == 1 and player.revive_quest == 0 and player.clear_streak == 0
    assert rec.hp_loss > 0  # the HP that brought the fall is not given back
    assert player.hp == rules.REVIVE_HP + rules.CHECKIN_HP + rules.FULL_CLEAR_HP


def test_backfill_can_finish_the_revive_quest(db, player):
    player.last_settled_day = D0 - timedelta(days=1)
    g = add_goal(db, "A")
    player.hp = 5
    engine.settle(db, player, D1)  # D0 missed: falls
    for d in (D1, D2):
        engine.check_in(db, player, g, d, rng=FixedRng())
        engine.settle(db, player, d + timedelta(days=1))
    d3, d4 = D0 + timedelta(days=3), D0 + timedelta(days=4)
    engine.settle(db, player, d4)  # d3 missed: revive quest back to 0
    db.commit()
    assert player.revive_quest == 0
    backfill(db, player, g, d4)
    assert player.revive_quest == -1
    assert player.hp == engine.max_hp(items.current_bonuses(db))
    assert player.stats["revives"] == 1


def test_unneeded_guard_crystal_comes_back(db, player, monkeypatch):
    real = items.current_bonuses
    monkeypatch.setattr(items, "current_bonuses", lambda s: {**real(s), "guard": 1})
    g = add_goal(db, "A")
    engine.settle(db, player, D2)  # D1 missed, the crystal takes the hit
    db.commit()
    assert player.hp == 100 and player.guard_week == engine.week_start(D1)
    backfill(db, player, g, D2)
    assert player.guard_week is None  # available again this week


def test_weekly_backfill_on_sunday_refunds_the_shortfall(db, player):
    sunday = date(2026, 12, 6)
    monday = sunday + timedelta(days=1)
    w = add_goal(db, "健身", kind="weekly", created=date(2026, 11, 20), weekly_target=2)
    player.last_settled_day = sunday - timedelta(days=1)
    engine.check_in(db, player, w, date(2026, 12, 3), rng=FixedRng())
    engine.settle(db, player, monday)  # Sunday closes the week one short
    db.commit()
    assert db.get(DayRecord, sunday).hp_loss == 10
    backfill(db, player, w, monday)
    assert db.get(DayRecord, sunday).hp_loss == 0
    assert engine.week_count(db, w.id, sunday) == 2


def test_decay_from_the_miss_is_given_back(db, player):
    g = add_goal(db, "A", created=D0 - timedelta(days=20))
    g.proficiency = 100
    db.add(CheckIn(goal_id=g.id, day=D0 - timedelta(days=6), exp=0))
    g.last_done_day = D0 - timedelta(days=6)
    db.commit()
    engine.settle(db, player, D2)  # D1 is the 7th idle day: decay
    db.commit()
    assert g.proficiency == 100 - rules.DECAY_PER_DAY
    backfill(db, player, g, D2)
    assert g.proficiency == 100 + rules.PROF_BY_DIFFICULTY[2]


def test_schema_upgrade_adds_the_backfill_column(tmp_path):
    url = f"sqlite:///{tmp_path / 'old.db'}"
    old = create_engine(url)
    with old.begin() as conn:
        conn.execute(text("CREATE TABLE checkin (id INTEGER PRIMARY KEY, goal_id INTEGER, day DATE)"))
        conn.execute(text("INSERT INTO checkin (goal_id, day) VALUES (1, '2026-12-01')"))
    eng = make_engine(url)
    upgrade_schema(eng)
    upgrade_schema(eng)  # running it again is harmless
    assert "backfill" in {c["name"] for c in inspect(eng).get_columns("checkin")}
    with eng.connect() as conn:
        assert conn.execute(text("SELECT backfill FROM checkin")).scalar() == 0


def test_backfill_api(tmp_path, monkeypatch):
    from datetime import datetime, timezone

    from fastapi.testclient import TestClient

    from app.api import get_now
    from app.config import Settings
    from app.main import create_app

    monkeypatch.setenv("LQ_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("LQ_PASSWORD", "hunter2")
    monkeypatch.setenv("LQ_COOKIE_SECURE", "false")
    app = create_app(Settings())
    now = {"value": datetime(2026, 12, 2, 4, 0, tzinfo=timezone.utc)}  # Dec 2, 12:00 SGT

    async def fake_now():
        return now["value"]

    app.dependency_overrides[get_now] = fake_now
    with TestClient(app) as c:
        assert c.post("/api/login", json={"password": "hunter2"}).status_code == 200
        c.post("/api/player", json={"name": "T", "weapon": "katana"})
        a = c.post("/api/goals", json={"name": "读书", "kind": "daily", "attribute": "INT"}).json()
        c.post("/api/goals", json={"name": "健身", "kind": "weekly", "weekly_target": 3, "attribute": "STR"})
        state = c.get("/api/state").json()
        assert state["backfill"] == {"day": "2026-12-01", "missed": 0, "goals": []}  # created today

        now["value"] = datetime(2026, 12, 3, 4, 0, tzinfo=timezone.utc)  # next day: Dec 2 was missed
        state = c.get("/api/state").json()
        assert state["backfill"]["day"] == "2026-12-02" and state["backfill"]["missed"] == 1
        assert [g["name"] for g in state["backfill"]["goals"]] == ["读书", "健身"]

        r = c.post(f"/api/goals/{a['id']}/backfill", json={"note": "其实读了"})
        assert r.status_code == 200
        body = r.json()
        assert any(e["type"] == "fullclear" for e in body["effects"])
        assert body["backfill"]["missed"] == 0 and [g["name"] for g in body["backfill"]["goals"]] == ["健身"]
        assert not next(g for g in body["goals"] if g["id"] == a["id"])["done_today"]

        assert c.post(f"/api/goals/{a['id']}/backfill", json={}).status_code == 400
        day = c.get("/api/day/2026-12-02").json()
        assert day["done"][0]["backfill"] and day["done"][0]["note"] == "其实读了" and day["full_clear"]
        assert c.get("/api/day/2026-12-02").json()["can_backfill"]
        assert not c.get("/api/day/2026-12-01").json()["can_backfill"]
        cal = c.get("/api/calendar/2026/12").json()
        assert next(d for d in cal["days"] if d["day"] == "2026-12-02")["backfilled"] == 1
        assert c.get("/api/export").json()["checkins"][0]["backfill"] is True
