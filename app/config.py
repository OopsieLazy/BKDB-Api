"""Settings read from environment variables or a local .env file.

Values that change between your laptop, the tests, and a future server belong
here instead of being hard-coded. The defaults below are used when nothing is
set, so the app still runs from the project root with zero setup.
"""

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # Read a local .env if present, and ignore extra keys so adding a new
    # setting later never breaks an older .env file.
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # SQLAlchemy URL for the local SQLite file. Put this file in .gitignore:
    # every person's library is their own data, not source code.
    database_url: str = "sqlite:///./bookshelf.db"

    # Local cover-image storage (M5.3). Generated filenames only; served under
    # /api/covers/<filename>. Keep this directory outside git.
    covers_dir: Path = Path("data/covers")

    # Browser origins allowed to call the API directly. Vite dev uses 5173.
    # In .env, write a JSON list:
    # CORS_ORIGINS=["http://localhost:5173","http://127.0.0.1:5173"]
    cors_origins: list[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
    ]


# One shared settings object. Other modules import this instead of re-reading
# the environment every time.
settings = Settings()
