from functools import lru_cache
from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    project_name: str = "MindScribe AI"
    api_v1_prefix: str = "/api/v1"
    secret_key: str
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 60
    refresh_token_expire_days: int = 7
    media_token_expire_minutes: int = 10
    database_url: str
    redis_url: str = "redis://localhost:6379/0"
    cors_origins: str = "http://localhost:5173"
    upload_dir: str = "../storage/uploads"
    max_upload_bytes: int = 524_288_000
    bcrypt_rounds: int = 12
    frontend_url: str = "http://localhost:5173"
    whisper_model: str = "small"
    whisper_compute_type: str = "int8"
    # CPU threads for the speech model. 0 picks up to 4; a small server should use 1 to save memory.
    whisper_threads: int = 0
    # Transcribe the audio in pieces of this many seconds so memory stays flat on a small server.
    # 0 reads the whole recording at once.
    whisper_piece_seconds: int = 0
    disable_worker: bool = False
    inline_processing: bool = False
    embedding_backend: str = "tfidf"
    cursor_enabled: bool = True
    cursor_api_key: str = ""
    cursor_model: str = "composer-2.5"
    # Folder holding the built website. Set on the server so one app serves both the site and the API.
    site_dir: str = ""

    @field_validator("database_url")
    @classmethod
    def use_psycopg_driver(cls, value: str) -> str:
        """Hosts such as Railway hand out postgres:// or postgresql:// URLs; this app talks to Postgres through psycopg."""
        for prefix in ("postgres://", "postgresql://"):
            if value.startswith(prefix):
                return "postgresql+psycopg://" + value[len(prefix) :]
        return value

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def site_path(self) -> Path | None:
        if not self.site_dir.strip():
            return None
        path = Path(self.site_dir).resolve()
        return path if (path / "index.html").is_file() else None

    @property
    def repo_root(self) -> Path:
        return Path(__file__).resolve().parents[3]

    @property
    def artifact_path(self) -> Path:
        path = self.repo_root / "ml" / "artifacts"
        path.mkdir(parents=True, exist_ok=True)
        return path

    @property
    def upload_path(self) -> Path:
        path = Path(self.upload_dir)
        if not path.is_absolute():
            path = (Path.cwd() / path).resolve()
        path.mkdir(parents=True, exist_ok=True)
        return path


@lru_cache
def get_settings() -> Settings:
    return Settings()
