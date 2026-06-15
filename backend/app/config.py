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

    # Pozn.: SECRET_KEY se po přechodu na RS256 už k podpisu JWT nepoužívá;
    # ponecháno kvůli zpětné kompatibilitě stávajících .env souborů.
    SECRET_KEY: str = "change-me-in-production-use-openssl-rand-hex-32"

    # JWT podpis: RS256 (asymetrický) — podpis privátním, ověření veřejným klíčem.
    # Lokálně: klíče v souborech (vygeneruj: python scripts/generate_jwt_keys.py).
    # Produkce (Railway): vlož celé PEM do JWT_PRIVATE_KEY / JWT_PUBLIC_KEY
    # (inline PEM má přednost před cestou k souboru).
    ALGORITHM: str = "RS256"
    JWT_PRIVATE_KEY: str = ""
    JWT_PUBLIC_KEY: str = ""
    JWT_PRIVATE_KEY_PATH: str = "keys/jwt_private.pem"
    JWT_PUBLIC_KEY_PATH: str = "keys/jwt_public.pem"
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
