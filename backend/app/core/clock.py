from datetime import datetime, timezone

from app.core import config


def now() -> datetime:
    return config.DEMO_NOW if config.DEMO_MODE else datetime.now(timezone.utc)
