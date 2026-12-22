from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    DATABASE_URL: str
    REDIS_URL: str
    JWT_SECRET_KEY: str
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 600
    ADMIN_NAME: str
    ADMIN_EMAIL: str
    ADMIN_PASSWORD: str
    WIDGET_HOST: str
    API_HOST: str
    DASHBOARD_ORIGINS: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]
    VISITOR_TOKEN_EXPIRE_HOURS: int = 24


settings = Settings()
