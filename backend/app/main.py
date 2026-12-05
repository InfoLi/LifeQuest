"""App factory. Run with: uvicorn app.main:create_app --factory"""

import asyncio
import logging
import sqlite3
from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse

from . import auth
from .api import router
from .config import Settings
from .db import Base, make_engine, make_sessionmaker, upgrade_schema

log = logging.getLogger("lifequest")


def backup_database(cfg: Settings) -> Path | None:
    """Daily SQLite snapshot into data/backups, keeping the newest `backup_keep`."""
    if not cfg.db_path.exists():
        return None
    folder = cfg.data_dir / "backups"
    folder.mkdir(exist_ok=True)
    target = folder / f"lifequest-{datetime.now():%Y%m%d}.db"
    if not target.exists():
        src = sqlite3.connect(cfg.db_path)
        dst = sqlite3.connect(target)
        with dst:
            src.backup(dst)
        src.close()
        dst.close()
        log.info("backup written: %s", target)
    for old in sorted(folder.glob("lifequest-*.db"))[: -cfg.backup_keep]:
        old.unlink()
    return target


async def backup_loop(cfg: Settings) -> None:
    while True:
        try:
            backup_database(cfg)
        except Exception:  # never let a backup failure take the app down
            log.exception("backup failed")
        await asyncio.sleep(3600)


def create_app(cfg: Settings | None = None) -> FastAPI:
    cfg = cfg or Settings()
    if not cfg.password:
        raise RuntimeError("LQ_PASSWORD is not set. Put it in the .env file.")

    engine = make_engine(f"sqlite:///{cfg.db_path}")
    Base.metadata.create_all(engine)
    upgrade_schema(engine)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        task = asyncio.create_task(backup_loop(cfg))
        yield
        task.cancel()

    app = FastAPI(title="LifeQuest", lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
    app.state.settings = cfg
    app.state.Session = make_sessionmaker(engine)
    app.state.login_limiter = auth.LoginLimiter()
    app.include_router(router)

    @app.api_route("/api/health", methods=["GET", "HEAD"])
    async def health():
        return {"ok": True}

    @app.exception_handler(404)
    async def not_found(request: Request, exc):
        if request.url.path.startswith("/api/"):
            return JSONResponse({"detail": getattr(exc, "detail", "Not Found")}, status_code=404)
        return JSONResponse({"detail": "Not Found"}, status_code=404)

    static = Path(cfg.static_dir).resolve() if cfg.static_dir else None
    if static and static.is_dir():

        # HEAD too, so uptime monitors and `curl -I` get 200 instead of 405
        @app.api_route("/{path:path}", methods=["GET", "HEAD"], include_in_schema=False)
        async def spa(path: str):
            if path.startswith("api/"):
                return JSONResponse({"detail": "Not Found"}, status_code=404)
            file = (static / path).resolve()
            if path and file.is_file() and static in file.parents:
                if path.startswith("assets/"):
                    headers = {"Cache-Control": "public, max-age=31536000, immutable"}
                else:
                    headers = {"Cache-Control": "no-cache"}
                return FileResponse(file, headers=headers)
            return FileResponse(static / "index.html", headers={"Cache-Control": "no-cache"})

    return app
