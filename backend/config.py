import os
from dotenv import load_dotenv

load_dotenv()


class Settings:
    APP_NAME: str = "GreenCompute 2.0 API"
    APP_VERSION: str = "2.0.0"
    ENVIRONMENT: str = os.getenv("ENVIRONMENT", "development")

    # CORS
    CORS_ORIGINS: list[str] = [
        o.strip()
        for o in os.getenv(
            "CORS_ORIGINS",
            "http://127.0.0.1:5173,http://localhost:5173,http://127.0.0.1:3000,http://localhost:3000",
        ).split(",")
        if o.strip()
    ]

    # Rate limiting
    RATE_LIMIT_PER_MINUTE: int = int(os.getenv("RATE_LIMIT_PER_MINUTE", "60"))

    # AI Providers (Backend-only secrets)
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "").strip()
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "").strip()

    # Configurable official model identifiers
    OPENAI_LIGHT_MODEL: str = os.getenv("OPENAI_LIGHT_MODEL", "gpt-4o-mini")
    OPENAI_ADV_MODEL: str = os.getenv("OPENAI_ADV_MODEL", "gpt-4o")
    GEMINI_LIGHT_MODEL: str = os.getenv("GEMINI_LIGHT_MODEL", "gemini-2.5-flash")
    GEMINI_ADV_MODEL: str = os.getenv("GEMINI_ADV_MODEL", "gemini-2.5-pro")

    # Live Carbon Intensity Providers (Backend-only secrets)
    ELECTRICITY_MAPS_API_KEY: str = os.getenv("ELECTRICITY_MAPS_API_KEY", "").strip()
    WATTTIME_USERNAME: str = os.getenv("WATTTIME_USERNAME", "").strip()
    WATTTIME_PASSWORD: str = os.getenv("WATTTIME_PASSWORD", "").strip()
    CARBON_CACHE_TTL_SECONDS: int = int(os.getenv("CARBON_CACHE_TTL_SECONDS", "600"))

    # Supabase (Service role key MUST stay backend-only)
    SUPABASE_URL: str = os.getenv("SUPABASE_URL", "").strip().rstrip("/")
    SUPABASE_ANON_KEY: str = os.getenv("SUPABASE_ANON_KEY", "").strip()
    SUPABASE_SERVICE_ROLE_KEY: str = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "").strip()
    SUPABASE_JWT_SECRET: str = os.getenv("SUPABASE_JWT_SECRET", "").strip()

    @property
    def supabase_configured(self) -> bool:
        return bool(self.SUPABASE_URL and self.SUPABASE_SERVICE_ROLE_KEY)

    @property
    def ai_providers_configured(self) -> dict[str, bool]:
        return {
            "openai": bool(self.OPENAI_API_KEY),
            "gemini": bool(self.GEMINI_API_KEY),
        }

    @property
    def carbon_providers_configured(self) -> dict[str, bool]:
        return {
            "electricity_maps": bool(self.ELECTRICITY_MAPS_API_KEY),
            "watttime": bool(self.WATTTIME_USERNAME and self.WATTTIME_PASSWORD),
        }


settings = Settings()
