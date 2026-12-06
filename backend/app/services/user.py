import logging
from datetime import datetime, timedelta, timezone

from pymongo import ReturnDocument

from app.audit.logger import log_event
from app.core import config
from app.core.errors import AppError
from app.core.security import Actor, dummy_hash, verify_password

log = logging.getLogger("fieldcollect.auth")


def normalise_email(email: str) -> str:
    return email.strip().lower()


def public_user(user: dict) -> dict:
    return {key: user[key] for key in ("id", "email", "full_name", "role", "organization_id")}


def _actor(user: dict) -> Actor:
    return Actor(user_id=user["id"], role=user["role"], organization_id=user["organization_id"])


async def authenticate(db, email: str, password: str) -> dict:
    email = normalise_email(email)
    now = datetime.now(timezone.utc)
    throttle = await db.login_attempts.find_one({"email": email})
    if throttle and throttle.get("locked_until") and throttle["locked_until"] > now:
        minutes = int((throttle["locked_until"] - now).total_seconds() // 60) + 1
        raise AppError(429, "ACCOUNT_LOCKED", f"Too many failed sign-in attempts. Try again in {minutes} minute(s).")

    user = await db.users.find_one({"email": email, "active": True}, {"_id": 0})
    password_ok = verify_password(password, user["password_hash"] if user else dummy_hash())
    if user and password_ok:
        await db.login_attempts.update_one({"email": email}, {"$set": {"failures": 0, "locked_until": None, "updated_at": now}}, upsert=True)
        await log_event(db, _actor(user), "ACCESS", "LOGIN_SUCCESS", "user", user["id"], None, {"email": user["email"]})
        return user

    state = await db.login_attempts.find_one_and_update(
        {"email": email}, {"$inc": {"failures": 1}, "$set": {"updated_at": now}}, upsert=True, return_document=ReturnDocument.AFTER
    )
    locked = state["failures"] >= config.MAX_FAILED_LOGINS
    if locked:
        await db.login_attempts.update_one({"email": email}, {"$set": {"failures": 0, "locked_until": now + timedelta(minutes=config.LOCK_MINUTES)}})
    log.info("login failed (known_user=%s, locked=%s)", bool(user), locked)
    if user:
        await log_event(db, _actor(user), "ACCESS", "LOGIN_FAILED", "user", user["id"], None, {"email": user["email"], "reason": "BAD_PASSWORD", "locked": locked})
    raise AppError(401, "INVALID_CREDENTIALS", "Email or password is incorrect.")
