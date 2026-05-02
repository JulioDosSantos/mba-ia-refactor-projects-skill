import os


class Settings:
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-only-not-for-prod")
    DB_PATH = os.getenv("DB_PATH", "loja.db")
    DEBUG = os.getenv("DEBUG", "false").lower() == "true"
    HOST = os.getenv("HOST", "0.0.0.0")
    PORT = int(os.getenv("PORT", "5000"))
    ALLOW_DANGEROUS_ADMIN_ENDPOINTS = (
        os.getenv("ALLOW_DANGEROUS_ADMIN_ENDPOINTS", "false").lower() == "true"
    )
    ADMIN_RESET_TOKEN = os.getenv("ADMIN_RESET_TOKEN")

    @classmethod
    def validate(cls):
        if cls.SECRET_KEY == "dev-only-not-for-prod" and not cls.DEBUG:
            raise RuntimeError(
                "SECRET_KEY env var is required when DEBUG is off"
            )


settings = Settings()
