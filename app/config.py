from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    DATABASE_URL: str = "postgresql://postgres:postgres@localhost:5432/shopflow"
    JWT_SECRET: str = "changethis"
    JWT_EXPIRE_MINUTES: int = 60 * 24  # 24 hours
    ENVIRONMENT: str = "development"

    class Config:
        env_file = ".env"


settings = Settings()
