import os


class Settings:
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-only-not-for-prod")
    DATABASE_URI = os.getenv("DATABASE_URI", "sqlite:///tasks.db")
    DEBUG = os.getenv("DEBUG", "false").lower() == "true"
    HOST = os.getenv("HOST", "0.0.0.0")
    PORT = int(os.getenv("PORT", "5000"))
    SMTP_HOST = os.getenv("SMTP_HOST", "smtp.gmail.com")
    SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
    SMTP_USER = os.getenv("SMTP_USER")
    SMTP_PASSWORD = os.getenv("SMTP_PASSWORD")


settings = Settings()
