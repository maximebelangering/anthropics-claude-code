"""Configuration loader for the trading bot."""

import os
from pathlib import Path

import yaml
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent


def load_config(config_path: str | None = None) -> dict:
    """Load configuration from YAML file and environment variables."""
    if config_path is None:
        config_path = BASE_DIR / "config.yaml"

    with open(config_path, "r") as f:
        config = yaml.safe_load(f)

    # Override with environment variables
    config["alpaca"] = {
        "api_key": os.getenv("ALPACA_API_KEY", ""),
        "secret_key": os.getenv("ALPACA_SECRET_KEY", ""),
        "base_url": os.getenv("ALPACA_BASE_URL", "https://paper-api.alpaca.markets"),
    }

    config["telegram"] = {
        "bot_token": os.getenv("TELEGRAM_BOT_TOKEN", ""),
        "chat_id": os.getenv("TELEGRAM_CHAT_ID", ""),
    }

    config["dashboard"]["secret_key"] = os.getenv(
        "DASHBOARD_SECRET_KEY", "dev-secret-key"
    )

    mode = os.getenv("TRADING_MODE")
    if mode:
        config["trading"]["mode"] = mode

    return config
