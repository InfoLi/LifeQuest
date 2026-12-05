"""Serving the built web app the way the Docker image does (LQ_STATIC_DIR)."""
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app


def make_client(tmp_path, monkeypatch):
    static = tmp_path / "static"
    (static / "assets").mkdir(parents=True)
    (static / "index.html").write_text("<!doctype html><title>LQ</title>")
    (static / "sw.js").write_text("// sw")
    (static / "assets" / "app-abc.js").write_text("console.log(1)")
    monkeypatch.setenv("LQ_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("LQ_STATIC_DIR", str(static))
    monkeypatch.setenv("LQ_PASSWORD", "hunter2")
    monkeypatch.setenv("LQ_COOKIE_SECURE", "false")  # TestClient talks plain http
    return TestClient(create_app(Settings()))


def test_static_get_and_head(tmp_path, monkeypatch):
    c = make_client(tmp_path, monkeypatch)
    for method in ("GET", "HEAD"):
        r = c.request(method, "/")
        assert r.status_code == 200 and r.headers["cache-control"] == "no-cache"
        assert c.request(method, "/sw.js").headers["cache-control"] == "no-cache"
        assert "immutable" in c.request(method, "/assets/app-abc.js").headers["cache-control"]
        assert c.request(method, "/calendar").status_code == 200          # SPA route falls back to index.html
        assert c.request(method, "/api/health").status_code == 200
    assert c.head("/").content == b""
    assert c.get("/").text.startswith("<!doctype html>")
    assert c.get("/api/nope").status_code == 404
    assert c.get("/../config.py").status_code in (200, 404) and b"LQ_PASSWORD" not in c.get("/../config.py").content


def test_refuses_to_start_without_password(tmp_path, monkeypatch):
    monkeypatch.setenv("LQ_DATA_DIR", str(tmp_path))
    monkeypatch.delenv("LQ_PASSWORD", raising=False)
    try:
        create_app(Settings())
    except RuntimeError as e:
        assert "LQ_PASSWORD" in str(e)
    else:
        raise AssertionError("app started without a password")


def test_timestamps_are_labelled_utc(tmp_path, monkeypatch):
    """SQLite returns naive datetimes; the browser must not mistake them for local time."""
    c = make_client(tmp_path, monkeypatch)
    with c:
        assert c.post("/api/login", json={"password": "hunter2"}).status_code == 200
        c.post("/api/player", json={"name": "测", "weapon": "katana"})
        g = c.post("/api/goals", json={"name": "读书", "kind": "daily"}).json()
        assert c.post(f"/api/goals/{g['id']}/checkin", json={}).status_code == 200
        state = c.get("/api/state").json()
        day = c.get(f"/api/day/{state['today']}").json()
        export = c.get("/api/export").json()

    def times(o):
        if isinstance(o, dict):
            for k, v in o.items():
                if k in ("time", "created_at") and isinstance(v, str):
                    yield v
                else:
                    yield from times(v)
        elif isinstance(o, list):
            for v in o:
                yield from times(v)

    found = [*times(state), *times(day), *times(export)]
    assert found, "expected some timestamps"
    assert all(t.endswith("+00:00") for t in found), found
