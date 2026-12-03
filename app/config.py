from pathlib import Path

from dotenv import load_dotenv
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=BASE_DIR / ".env", extra="ignore")
    deepseek_api_key: str
    deepseek_base_url: str = "https://api.deepseek.com"
    model: str = "deepseek-flash"  # 抽出来：换 flash/v4-pro 只改 .env
    request_timeout: float = 30.0


settings = Settings()
