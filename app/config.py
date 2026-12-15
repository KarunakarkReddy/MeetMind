from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "MeetMind"
    database_url: str = "sqlite:///./storage/meetmind.db"
    storage_dir: Path = Path("storage")
    recordings_dir: Path = Path("storage/recordings")
    chroma_dir: Path = Path("storage/chroma")
    secrets_dir: Path = Path("secrets")
    max_recording_mb: int = 1000

    whisper_model: str = "base"
    whisper_device: str = "cpu"
    whisper_compute_type: str = "int8"
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    enable_reranker: bool = False
    reranker_model: str = "cross-encoder/ms-marco-MiniLM-L-6-v2"

    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "qwen2.5:3b"
    ollama_timeout_seconds: int = 180

    google_client_secret_file: Path = Path("secrets/google_client_secret.json")
    google_token_file: Path = Path("secrets/google_token.json")

    zoom_account_id: str = ""
    zoom_client_id: str = ""
    zoom_client_secret: str = ""
    zoom_access_token: str = ""
    zoom_user_id: str = "me"
    zoom_lookback_days: int = 30

    ms_client_id: str = ""
    ms_tenant_id: str = "common"
    ms_graph_access_token: str = ""
    ms_graph_token_file: Path = Path("secrets/teams_token.json")


settings = Settings()
for folder in (settings.storage_dir, settings.recordings_dir, settings.chroma_dir, settings.secrets_dir):
    folder.mkdir(parents=True, exist_ok=True)
