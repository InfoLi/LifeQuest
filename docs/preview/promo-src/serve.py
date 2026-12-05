import random, sys
from datetime import datetime, timezone
sys.path.insert(0, "/f/LifeQuest/backend")
import uvicorn
from app.api import get_now
from app.config import Settings
from app.main import create_app

random.seed(int(sys.argv[1]) if len(sys.argv) > 1 else 1)

# Camera take: the boss coffer uses a fixed seed (95) whose natural roll shows N, R, SR and UR.
from app.game import engine
_open = engine.open_pack
def _open_pack(db, player, pack, today, rng=random):
    return _open(db, player, pack, today, rng=random.Random(95) if pack.kind == "boss" else rng)
engine.open_pack = _open_pack
app = create_app(Settings())
async def fake_now():
    return datetime(2026, 12, 5, 13, 0, tzinfo=timezone.utc)  # 21:00 in Singapore
app.dependency_overrides[get_now] = fake_now
uvicorn.run(app, host="127.0.0.1", port=8770, log_level="warning")
