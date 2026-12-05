"""Runtime configuration, read from environment variables."""

import os
import secrets
from pathlib import Path


def _bool(name: str, default: bool) -> bool:
    value = os.environ.get(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


class Settings:
    def __init__(self) -> None:
        self.data_dir = Path(os.environ.get("LQ_DATA_DIR", "./data")).resolve()
        self.password = os.environ.get("LQ_PASSWORD", "")
        self.static_dir = os.environ.get("LQ_STATIC_DIR", "")
        # Cookies are marked Secure in production (served over HTTPS behind nginx).
        self.cookie_secure = _bool("LQ_COOKIE_SECURE", True)
        self.session_days = int(os.environ.get("LQ_SESSION_DAYS", "90"))
        self.backup_keep = int(os.environ.get("LQ_BACKUP_KEEP", "14"))

        # Optional LLM (OpenAI-compatible). Empty = disabled, templates are used.
        self.llm_base_url = os.environ.get("LQ_LLM_BASE_URL", "")
        self.llm_api_key = os.environ.get("LQ_LLM_API_KEY", "")
        self.llm_model = os.environ.get("LQ_LLM_MODEL", "")

        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.secret = os.environ.get("LQ_SECRET", "") or self._load_or_create_secret()

    @property
    def db_path(self) -> Path:
        return self.data_dir / "lifequest.db"

    def _load_or_create_secret(self) -> str:
        path = self.data_dir / "secret.key"
        if path.exists():
            return path.read_text().strip()
        value = secrets.token_urlsafe(48)
        path.write_text(value)
        try:
            path.chmod(0o600)
        except OSError:
            pass
        return value
