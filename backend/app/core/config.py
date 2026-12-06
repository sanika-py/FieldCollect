import os
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[2] / ".env")

APP_VERSION = "0.7.0"
DEMO_NOW = datetime(2026, 12, 5, 10, 0, 0, tzinfo=timezone.utc)

MONGO_URL = os.environ["MONGO_URL"]
DB_NAME = os.environ["DB_NAME"]
CORS_ORIGINS = os.environ["CORS_ORIGINS"].split(",")
FRESHNESS_HOURS = int(os.environ["FRESHNESS_HOURS"])
DEMO_MODE = os.environ["DEMO_MODE"].strip().lower() == "true"
DEMO_ACCESS = DEMO_MODE and os.environ["DEMO_ACCESS"].strip().lower() == "true"
JWT_SECRET = os.environ["JWT_SECRET"]
COOKIE_SECURE = os.environ["COOKIE_SECURE"].strip().lower() == "true"
EMERGENT_EMAIL_KEY = os.environ["EMERGENT_EMAIL_KEY"]
EMAIL_FROM_NAME = os.environ["EMAIL_FROM_NAME"]
DEMO_REQUEST_NOTIFY_EMAIL = os.environ["DEMO_REQUEST_NOTIFY_EMAIL"]

SESSION_HOURS = 8
MAX_FAILED_LOGINS = 5
LOCK_MINUTES = 15

CONTACT_WINDOW_START = "08:00"
CONTACT_WINDOW_END = "19:00"
