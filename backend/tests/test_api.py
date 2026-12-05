from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient

from app.api import get_now
from app.config import Settings
from app.main import create_app

NOW = {"value": datetime(2026, 12, 2, 4, 0, tzinfo=timezone.utc)}  # 12:00 SGT


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("LQ_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("LQ_PASSWORD", "hunter2")
    monkeypatch.setenv("LQ_COOKIE_SECURE", "false")
    app = create_app(Settings())

    async def fake_now():
        return NOW["value"]

    app.dependency_overrides[get_now] = fake_now
    with TestClient(app) as c:
        yield c


def login(c):
    assert c.post("/api/login", json={"password": "hunter2"}).status_code == 200


def test_requires_login(client):
    assert client.get("/api/state").status_code == 401
    assert client.post("/api/login", json={"password": "nope"}).status_code == 401
    assert client.get("/api/session").json() == {"logged_in": False, "has_player": False}


def test_full_flow(client):
    login(client)
    assert client.get("/api/state").status_code == 409  # no character yet
    meta = client.get("/api/meta").json()
    assert len(meta["quest_templates"]) > 0

    r = client.post("/api/player", json={"name": "桐", "weapon": "katana"})
    assert r.status_code == 200
    assert client.get("/api/session").json() == {"logged_in": True, "has_player": True}

    g = client.post("/api/goals", json={"name": "早起", "kind": "daily", "attribute": "AGI"}).json()
    w = client.post("/api/goals", json={"name": "健身", "kind": "weekly", "weekly_target": 3, "attribute": "STR"}).json()
    assert w["weekly_target"] == 3 and w["week_count"] == 0

    r = client.post(f"/api/goals/{g['id']}/checkin", json={"note": "六点半"})
    assert r.status_code == 200
    body = r.json()
    assert body["player"]["total_exp"] > 0
    assert body["player"]["weapon_role"] == "太刀使"
    assert "托尔巴纳" in body["player"]["region"]
    assert body["player"]["companion"]["quote"]
    assert any(e["type"] == "fullclear" for e in body["effects"])
    assert body["goals"][0]["done_today"] is True
    assert client.post(f"/api/goals/{g['id']}/checkin", json={}).status_code == 400

    st_res = client.get("/api/story").json()
    assert st_res["unlocked"] >= 2 and st_res["unread"] >= 2
    st_read = client.post("/api/story/read", json={"key": "all"}).json()
    assert st_read["unread"] == 0 and st_read["player"]["badges"]["story"] == 0

    cal = client.get("/api/calendar/2026/12").json()
    today = next(d for d in cal["days"] if d["day"] == "2026-12-02")
    assert today["state"] == "today" and today["done"] == 1 and today["full_clear"]

    day = client.get("/api/day/2026-12-02").json()
    assert day["done"][0]["note"] == "六点半"

    ch = client.get("/api/character").json()
    assert ch["skills"][0]["proficiency"] == 10
    assert ch["titles"] == []  # titles come from claiming commendations
    ach = client.get("/api/achievements").json()["achievements"]
    first = next(a for a in ach if a["key"] == "checkin_1")
    assert first["achieved"] and not first["claimed"]
    r = client.post("/api/achievements/checkin_1/claim").json()
    assert any(e["type"] == "title" for e in r["effects"])
    assert client.post("/api/achievements/checkin_1/claim").status_code == 400
    r = client.patch("/api/player", json={"title_key": "ach_checkin_1"})
    assert r.json()["title"] == "起始镇剑士"

    assert client.delete(f"/api/goals/{g['id']}/checkin").status_code == 200
    state = client.get("/api/state").json()
    assert state["player"]["total_exp"] == 0


def test_packs_items_and_shop(client):
    login(client)
    client.post("/api/player", json={"name": "A", "weapon": "spear"})
    sup = client.get("/api/supply").json()
    assert len(sup["packs"]) == 1  # starter coffer
    pack = sup["packs"][0]
    r = client.post(f"/api/packs/{pack['id']}/open").json()
    assert len(r["items"]) == 1
    item = r["items"][0]
    assert item["serial"] and item["main"]["label"] and r["player"]["badges"]["packs"] == 0
    assert client.post(f"/api/packs/{pack['id']}/open").status_code == 400

    inv = client.post(f"/api/items/{item['id']}/equip", json={}).json()
    slot = "weapon" if item["slot"] == "weapon" else "armor" if item["slot"] == "armor" else "acc1"
    assert inv["equipped"][slot]["id"] == item["id"]
    assert client.post("/api/items/salvage", json={"ids": [item["id"]]}).status_code == 400  # equipped
    client.post(f"/api/items/{item['id']}/unequip")
    r = client.post("/api/items/salvage", json={"ids": [item["id"]]}).json()
    assert r["coins"] == item["salvage"] and r["items"] == []

    shop = client.post("/api/rewards", json={"name": "奶茶", "price": 5, "icon": "🧋"}).json()
    rid = shop["rewards"][0]["id"]
    coins = shop["coins"]
    assert coins == item["salvage"]
    if coins >= 5:
        r = client.post(f"/api/rewards/{rid}/redeem").json()
        assert r["coins"] == coins - 5 and r["history"][0]["name"] == "奶茶"
    client.post("/api/rewards", json={"name": "新耳机", "price": 99999})
    rid2 = client.get("/api/shop").json()["rewards"][-1]["id"]
    assert client.post(f"/api/rewards/{rid2}/redeem").status_code == 400


def test_report(client):
    login(client)
    client.post("/api/player", json={"name": "A", "weapon": "rapier"})
    g = client.post("/api/goals", json={"name": "读书", "kind": "daily"}).json()
    client.post(f"/api/goals/{g['id']}/checkin", json={})
    rep = client.get("/api/report/week").json()
    assert rep["summary"]["checkins"] == 1 and rep["summary"]["rate"] == 1.0
    assert rep["briefing"]["speaker"] == "「鼠」阿尔戈"
    assert rep["goals"][0]["done"] == 1
    assert client.get("/api/report/month").json()["summary"]["full_clear_days"] == 1
    assert client.get("/api/report/year").status_code == 400


def test_next_day_settlement_notice(client):
    login(client)
    client.post("/api/player", json={"name": "A", "weapon": "rapier"})
    client.post("/api/goals", json={"name": "读书", "kind": "daily"})
    NOW["value"] = datetime(2026, 12, 4, 4, 0, tzinfo=timezone.utc)  # two days later
    try:
        state = client.get("/api/state").json()
    finally:
        NOW["value"] = datetime(2026, 12, 2, 4, 0, tzinfo=timezone.utc)
    # Dec 3 was missed, but a new player is protected for the first weeks.
    assert state["player"]["hp"] == 100 and state["player"]["grace_days_left"] > 0
    texts = [n["text"] for n in state["notices"]]
    assert any("12月3日战况结算" in t and "前线适应期" in t for t in texts)
    client.post("/api/notices/ack", json={"ids": [n["id"] for n in state["notices"]]})
