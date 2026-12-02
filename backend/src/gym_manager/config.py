from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """App configuration, read from environment variables prefixed with ``GYM_``.

    A local ``.env`` file is also read, if present. Defaults match the
    docker-compose Postgres, so local dev works with zero config.
    """

    model_config = SettingsConfigDict(env_prefix="GYM_", env_file=".env", extra="ignore")

    database_url: str = "postgresql+psycopg://gym:gym@localhost:5432/gym_manager"
