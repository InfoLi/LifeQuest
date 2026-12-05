"""Tests for LifeQuest v1.0: 100F finale & EX cycle, side quests, festivals, easter eggs, Dual Blades, and export."""

from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.api import get_now
from app.config import Settings
from app.db import Base, make_engine, make_sessionmaker
from app.game import achievements, assets, easter_eggs, engine, festivals, items, rules, sidequests, story
from app.main import create_app
from app.models import AchievementState, Item, Title

from .test_engine import D0, FixedRng, add_goal


class AlwaysCritRng:
    def random(self):
        return 0.01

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
    p = engine.create_player(db, "Tester", "one_handed", D0)
    p.difficulty = "standard"
    p.created_day = D0 - timedelta(days=rules.GRACE_DAYS)
    db.commit()
    return p


def test_100f_finale_and_new_cycle_ex(db, player):
    player.floor = 100
    player.exploration = 100.0
    player.boss_hp = 50
    g = add_goal(db, "终局之剑", kind="todo", difficulty=3)

    effects = engine.check_in(db, player, g, D0, rng=FixedRng())
    db.commit()

    assert any(e["type"] == "aincrad_cleared" for e in effects)
    assert player.floor == 100
    assert player.boss_hp is None
    assert player.stats["aincrad_cleared"] == 1
    assert player.stats["awaiting_new_cycle"] is True
    assert db.get(Title, "aincrad_liberator") is not None
    assert db.get(AchievementState, "floor_100") is not None
    assert "epilogue" in story.unlocked_keys(player)
    assert any(it.name == "解放者圣盾剑" and it.origin.get("lore") for it in db.scalars(select(Item)).all())

    # Check-ins while resting at Ruby Palace summit still work cleanly
    g2 = add_goal(db, "红玉宫巡礼", kind="todo")
    engine.check_in(db, player, g2, D0, rng=FixedRng())
    assert player.floor == 100 and player.boss_hp is None

    # Start New Cycle EX
    ex_effects = engine.start_new_cycle(db, player, D0)
    db.commit()
    assert any(e["type"] == "new_cycle" and e["cycle"] == 2 for e in ex_effects)
    assert player.floor == 1 and player.exploration == 0.0 and player.stats["cycle"] == 2
    assert player.stats["awaiting_new_cycle"] is False
    assert db.get(AchievementState, "ex_cycle") is not None
    # Chronicle & floor count do not regress
    assert "epilogue" in story.unlocked_keys(player)
    assert achievements.metrics(db, player, D0)["floors"] >= 100


def test_sidequest_chain_full_completion(db, player):
    # anneal_blade unlocks at 1F: stage 0 needs 3 checkins, stage 1 needs 5 AGI-weighted, stage 2 needs 1 full clear
    goals = [add_goal(db, f"T{i}", kind="todo", attribute="AGI") for i in range(6)]
    for g in goals[:3]:
        engine.check_in(db, player, g, D0, rng=FixedRng())
    assert sidequests.ready_count(player) >= 1

    res0, eff0 = sidequests.advance(db, player, "anneal_blade", D0)
    assert not res0["completed"]
    assert any(e["type"] == "sidequest" for e in eff0)

    # Stage 1: AGI todo counts +2 each -> 3 todos = 6 >= 5
    for g in goals[3:6]:
        engine.check_in(db, player, g, D0, rng=FixedRng())
    res1, _ = sidequests.advance(db, player, "anneal_blade", D0)
    assert not res1["completed"]

    # Stage 2: 1 full clear
    d = add_goal(db, "日常晨训", kind="daily", attribute="AGI")
    engine.check_in(db, player, d, D0, rng=FixedRng())
    res2, eff2 = sidequests.advance(db, player, "anneal_blade", D0)
    achievements.evaluate(db, player, D0, eff2)
    db.commit()

    assert res2["completed"] is True
    assert sidequests.completed_count(player) == 1
    assert db.get(Title, "sq_anneal_blade") is not None
    assert db.get(AchievementState, "side_1") is not None
    relic = db.scalar(select(Item).where(Item.name == "韧炼之剑"))
    assert relic is not None and relic.rarity == "SR" and relic.origin.get("lore")


def test_festivals_real_world_and_sao_dates(db, player):
    # Christmas 2026: Red-Nosed Reindeer event
    xmas = date(2026, 12, 24)
    active = festivals.active_festival(xmas)
    assert active is not None and active["key"] == "christmas"
    assert festivals.active_buffs(xmas)["boss_dmg"] == 25

    g1 = add_goal(db, "平安夜修行1", kind="todo", created=xmas)
    g2 = add_goal(db, "平安夜修行2", kind="todo", created=xmas)
    engine.check_in(db, player, g1, xmas, rng=FixedRng())
    engine.check_in(db, player, g2, xmas, rng=FixedRng())

    eff = festivals.claim(db, player, "christmas", xmas)
    achievements.evaluate(db, player, xmas, eff)
    db.commit()

    assert any(e["type"] == "festival" for e in eff)
    assert db.get(Title, "fest_xmas_reindeer") is not None
    assert db.get(AchievementState, "fest_1") is not None
    assert "christmas_reindeer" in easter_eggs.discovered(player)
    assert db.scalar(select(Item).where(Item.name == "还魂的圣晶石")) is not None

    # Lunar Spring Festival 2026 (Feb 17) & SAO Anniversary (Nov 6)
    assert festivals.active_festival(date(2026, 2, 17))["key"] == "spring_festival"
    assert festivals.active_festival(date(2026, 11, 6))["key"] == "sao_anniversary"
    assert festivals.active_festival(date(2026, 9, 30))["key"] == "asuna_birthday"


def test_dual_blades_awakening_and_starburst_stream(db, player):
    player.attr_agi = 60
    g = add_goal(db, "极速突刺", kind="daily", attribute="AGI")
    g.proficiency = 500
    player.exploration = 100.0
    player.boss_hp = 5000

    # First check-in awakens Dual Blades
    eff1 = engine.check_in(db, player, g, D0, rng=FixedRng())
    assert player.stats.get("dual_blades") is True
    assert any(e["type"] == "dual_blades" for e in eff1)
    assert "dual_blades_awakening" in story.unlocked_keys(player)
    assert db.get(AchievementState, "dual_blades") is not None

    # Next boss attack with AlwaysCritRng triggers Starburst Stream 16-hit!
    g2 = add_goal(db, "杂烩兔狩猎", kind="todo", attribute="AGI")
    eff2 = engine.check_in(db, player, g2, D0, rng=AlwaysCritRng())
    dmg_ev = next(e for e in eff2 if e["type"] == "damage")
    assert dmg_ev["starburst"] is True and dmg_ev["move"] == "星爆气流斩"
    assert "ragout_quest" in easter_eggs.discovered(player)
    assert "starburst_stream" in easter_eggs.discovered(player)
    assert db.get(AchievementState, "starburst_1") is not None


def test_v1_api_endpoints_and_export(tmp_path, monkeypatch):
    monkeypatch.setenv("LQ_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("LQ_PASSWORD", "hunter2")
    monkeypatch.setenv("LQ_COOKIE_SECURE", "false")
    app = create_app(Settings())

    async def fake_now():
        return datetime(2026, 11, 6, 5, 0, tzinfo=timezone.utc)  # 13:00 SGT on SAO Launch Day!

    app.dependency_overrides[get_now] = fake_now
    with TestClient(app) as c:
        assert c.post("/api/login", json={"password": "hunter2"}).status_code == 200
        assert c.post("/api/player", json={"name": "Kirito", "weapon": "one_handed"}).status_code == 200

        state = c.get("/api/state").json()
        assert state["player"]["festival"]["key"] == "sao_anniversary"
        assert state["player"]["sidequests"]["total"] == 10

        # Trigger interactive easter eggs
        e1 = c.post("/api/easter-eggs/no_logout", json={}).json()
        assert e1["newly_discovered"] is True
        e2 = c.post("/api/easter-eggs/partner_chatter", json={"speaker": "asuna"}).json()
        assert e2["quote"]

        # Check trophies includes easter eggs
        ach = c.get("/api/achievements").json()
        assert ach["easter_eggs"]["found"] >= 3  # canon_name + no_logout + partner_chatter

        # Export JSON backup
        exp = c.get("/api/export").json()
        assert exp["version"] == "1.0.2" and exp["player"]["name"] == "Kirito"


def test_all_asset_paths_exist():
    pub = Path(__file__).resolve().parents[2] / "frontend" / "public"
    paths = set(assets.CHARACTER_SPRITES.values()) | set(assets.BOSS_SPRITES.values()) | set(assets.CHAPTER_SCENES.values())
    for f in range(1, 101):
        paths.add(assets.floor_scene(f, 0.0, False))
        paths.add(assets.floor_scene(f, 60.0, False))
        paths.add(assets.floor_scene(f, 100.0, True))
        m = assets.floor_monster(f, 0.0)
        if m:
            paths.add(m["sprite"])
    for q in sidequests.SIDEQUESTS:
        if q.get("scene"):
            paths.add(q["scene"])
    for p in paths:
        assert p and (pub / p.lstrip("/")).is_file(), f"Missing asset: {p}"
