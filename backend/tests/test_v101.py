"""Tests for LifeQuest v1.0.1: undo takes back side-quest / festival / counter progress,
overlapping festivals run side by side, and the export holds every record."""

from datetime import date, datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient

from app.api import get_now
from app.config import Settings
from app.db import Base, make_engine, make_sessionmaker
from app.game import engine, festivals, rules, sidequests
from app.main import create_app

from .test_engine import D0, FixedRng, add_goal
from .test_v1 import AlwaysCritRng


@pytest.fixture
def db():
    eng = make_engine("sqlite://")
    Base.metadata.create_all(eng)
    with make_sessionmaker(eng)() as session:
        yield session


@pytest.fixture
def player(db):
    p = engine.create_player(db, "Tester", "one_handed", D0)
    p.difficulty = "standard"
    p.created_day = D0 - timedelta(days=rules.GRACE_DAYS)
    db.commit()
    return p


def sq(player, key="anneal_blade"):
    return sidequests._entry(sidequests._state_map(player), key)


def test_checkin_undo_loop_leaves_no_side_quest_progress(db, player):
    g = add_goal(db, "读书", created=D0 - timedelta(days=1))
    for _ in range(10):
        engine.check_in(db, player, g, D0, rng=FixedRng())
        engine.undo_check_in(db, player, g, D0)
    assert sq(player)["progress"] == 0
    assert sidequests.ready_count(player) == 0

    engine.check_in(db, player, g, D0, rng=FixedRng())
    assert sq(player)["progress"] == 1


def test_undo_after_advancing_keeps_the_stage(db, player):
    goals = [add_goal(db, f"委托{i}", kind="todo") for i in range(3)]
    for g in goals:
        engine.check_in(db, player, g, D0, rng=FixedRng())
    sidequests.advance(db, player, "anneal_blade", D0)
    assert sq(player)["stage"] == 1
    engine.undo_check_in(db, player, goals[0], D0)
    assert sq(player)["stage"] == 1 and sq(player)["progress"] == 0


def test_full_clear_side_quest_progress_follows_the_full_clear(db, player):
    stats = dict(player.stats)
    stats["side_quests"] = {"anneal_blade": {"stage": 2, "progress": 0}}  # the full-clear stage
    player.stats = stats
    a = add_goal(db, "A", created=D0 - timedelta(days=1))
    b = add_goal(db, "B", created=D0 - timedelta(days=1))
    engine.check_in(db, player, a, D0, rng=FixedRng())
    engine.check_in(db, player, b, D0, rng=FixedRng())  # completes the full clear
    assert sq(player)["progress"] == 1
    engine.undo_check_in(db, player, a, D0)  # undoing the *other* daily also ends the full clear
    assert sq(player)["progress"] == 0
    engine.check_in(db, player, a, D0, rng=FixedRng())
    assert sq(player)["progress"] == 1


def test_undo_takes_back_counters(db, player):
    g = add_goal(db, "早起", kind="todo")
    early = datetime(2026, 11, 30, 21, 0, tzinfo=timezone.utc)  # 05:00 in Singapore
    engine.check_in(db, player, g, D0, rng=FixedRng(), now=early)
    assert player.stats["early"] == 1
    engine.undo_check_in(db, player, g, D0)
    assert player.stats["early"] == 0

    late = datetime(2026, 11, 30, 17, 0, tzinfo=timezone.utc)  # 01:00 in Singapore
    engine.check_in(db, player, g, D0, rng=FixedRng(), now=late)
    assert player.stats["late_night"] == 1
    engine.undo_check_in(db, player, g, D0)
    assert player.stats["late_night"] == 0

    stats = dict(player.stats)
    stats["dual_blades"] = True
    player.stats = stats
    player.exploration, player.boss_hp = 100.0, rules.boss_max_hp(1)
    engine.check_in(db, player, g, D0, rng=AlwaysCritRng())
    assert player.stats["starburst_count"] == 1
    engine.undo_check_in(db, player, g, D0)
    assert player.stats["starburst_count"] == 0
    assert player.boss_hp == rules.boss_max_hp(1)


def test_overlapping_festivals_both_run(db, player):
    day = date(2028, 10, 3)  # Mid-Autumn falls inside the National Day week
    keys = [f["key"] for f in festivals.active_festivals(day)]
    assert keys == ["national_day", "mid_autumn"]
    running = festivals.active_festivals(day)
    buffs = festivals.active_buffs(day)
    for k in festivals.BUFF_KEYS:
        assert buffs[k] == max(f["buffs"].get(k, 0) for f in running)

    g = add_goal(db, "赏月", kind="todo", created=day)
    engine.check_in(db, player, g, day, rng=FixedRng())
    fmap = player.stats["festivals"]
    assert fmap["2028:national_day"]["progress"] == 1 and fmap["2028:mid_autumn"]["progress"] == 1
    engine.undo_check_in(db, player, g, day)
    fmap = player.stats["festivals"]
    assert fmap["2028:national_day"]["progress"] == 0 and fmap["2028:mid_autumn"]["progress"] == 0

    target = max(f["target"] for f in running)
    for i in range(target):
        engine.check_in(db, player, add_goal(db, f"赏月{i}", kind="todo", created=day), day, rng=FixedRng())
    for key in keys:
        festivals.claim(db, player, key, day)
    assert all(v.get("claimed_day") for v in player.stats["festivals"].values())


def test_every_festival_gets_its_days_through_2040():
    for y in range(2025, 2041):
        specs = festivals.year_festivals(y)
        assert {"spring_festival", "dragon_boat", "qixi", "mid_autumn"} <= {f["key"] for f in specs}, y
        for f in specs:
            assert any(a["key"] == f["key"] for a in festivals.active_festivals(f["start"])), (y, f["key"])


def test_export_holds_every_record(tmp_path, monkeypatch):
    monkeypatch.setenv("LQ_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("LQ_PASSWORD", "hunter2")
    monkeypatch.setenv("LQ_COOKIE_SECURE", "false")
    app = create_app(Settings())

    async def fake_now():
        return datetime(2026, 12, 5, 5, 0, tzinfo=timezone.utc)

    app.dependency_overrides[get_now] = fake_now
    with TestClient(app) as c:
        c.post("/api/login", json={"password": "hunter2"})
        c.post("/api/player", json={"name": "Tester", "weapon": "one_handed"})
        gid = c.post("/api/goals", json={"name": "读书", "kind": "daily"}).json()["id"]
        assert c.post(f"/api/goals/{gid}/checkin", json={"note": "读完第三章"}).status_code == 200

        exp = c.get("/api/export").json()
        assert exp["version"] == "1.0.3"
        assert exp["checkins"][0]["note"] == "读完第三章" and exp["checkins"][0]["goal"] == "读书"
        assert exp["events"] and exp["packs"]
        assert "undo_log" not in exp["player"]["stats"]
