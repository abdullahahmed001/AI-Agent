from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv


ROOT_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT_DIR / "data"
NOTES_FILE = DATA_DIR / "notes.json"

load_dotenv(ROOT_DIR / ".env")


def get_openai_api_key() -> str:
    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError(
            "OPENAI_API_KEY is not set. Copy .env.example to .env and add your API key."
        )
    return api_key


def get_model_name() -> str:
    return os.getenv("OPENAI_MODEL", "gpt-5.4-mini").strip() or "gpt-5.4-mini"


def get_auth_secret() -> str:
    return os.getenv("AUTH_SECRET", "local-dev-secret-change-me").strip() or "local-dev-secret-change-me"
