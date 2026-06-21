from dataclasses import dataclass
import os

from dotenv import load_dotenv


@dataclass(slots=True)
class Settings:
    bot_token: str
    database_url: str


def load_settings() -> Settings:
    load_dotenv()
    bot_token = os.getenv("BOT_TOKEN", "").strip()
    database_url = os.getenv("DATABASE_URL", "").strip()

    if not bot_token:
        raise ValueError("BOT_TOKEN is not set in environment")
    if not database_url:
        raise ValueError("DATABASE_URL is not set in environment")

    return Settings(bot_token=bot_token, database_url=database_url)
