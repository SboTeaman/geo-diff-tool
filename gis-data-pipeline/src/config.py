from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    DATABASE_URL: str
    API_KEY: str
    CORS_ORIGINS: list[str] = ["http://localhost:3000"]
    RATE_LIMIT_PER_MINUTE: int = 100
    FILTERABLE_COLUMNS: list[str] = ["name", "geom_type", "dataset_id", "import_date"]
    MAX_EXPORT_PER_HOUR: int = 10
    MAX_FILE_SIZE_BYTES: int = 50 * 1024 * 1024  # gpd.read_file() loads the entire file into memory — keep this limit low
    CHUNK_SIZE: int = 5000

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
