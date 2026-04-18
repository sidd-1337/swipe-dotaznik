from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
    )

    PROJECT_NAME: str = "Swipe Dotazník API"
    API_V1_PREFIX: str = "/api/v1"

    # Railway: nastavit jako env var, např.:
    #   DATABASE_URL=postgresql://postgres:heslo@postgres.railway.internal:5432/railway
    DATABASE_URL: str = "postgresql://postgres:postgres@localhost:5432/swipe_dotaznik"

    # Railway: vygenerovat pomocí: openssl rand -hex 32
    SECRET_KEY: str = "change-me-in-production-use-openssl-rand-hex-32"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # Railway: nastavit silné heslo, např.:
    #   FIRST_ADMIN_EMAIL=admin@swipedotaznik.cz
    #   FIRST_ADMIN_PASSWORD=<silne-heslo>
    FIRST_ADMIN_EMAIL: str = "admin@swipedotaznik.cz"
    FIRST_ADMIN_PASSWORD: str = "admin123"

    # Railway: POVINNÉ — nastavit jako JSON string env var, např.:
    #   CORS_ORIGINS='["https://frontend-xyz.up.railway.app"]'
    # pydantic-settings v2 parsuje list[str] z env var nativně jako JSON.
    # Lokálně: přidej do .env souboru: CORS_ORIGINS='["http://localhost:3000"]'
    CORS_ORIGINS: list[str] = []  # prázdné — v produkci MUSÍ být nastaven env var


settings = Settings()
