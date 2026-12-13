from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    database_url: str = "postgresql+psycopg://app_user:change-me@127.0.0.1:5432/document_intelligence"
    groq_api_key: str = ""
    groq_model: str = "openai/gpt-oss-20b"
    allow_external_ai: bool = False
    chroma_host: str = "127.0.0.1"
    chroma_port: int = 8001
    upload_dir: Path = Path("storage/uploads")
    max_upload_mb: int = 50
    frontend_origin: str = "http://localhost:5173"


settings = Settings()
