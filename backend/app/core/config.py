import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[2] / ".env")

APP_VERSION = "0.1.0"

MONGO_URL = os.environ["MONGO_URL"]
DB_NAME = os.environ["DB_NAME"]
CORS_ORIGINS = os.environ["CORS_ORIGINS"].split(",")
FRESHNESS_HOURS = int(os.environ["FRESHNESS_HOURS"])
DEMO_MODE = os.environ["DEMO_MODE"].strip().lower() == "true"

CONTACT_WINDOW_START = "08:00"
CONTACT_WINDOW_END = "19:00"
