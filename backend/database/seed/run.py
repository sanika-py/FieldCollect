import asyncio
import os

from app.core.indexes import ensure_indexes
from app.models.entities import MODELS, TENANT_FREE
from database.seed import data as d
from database.seed.builder import build_all

PASSWORD_ENV = ("SEED_PASSWORD_MANAGER", "SEED_PASSWORD_AGENT", "SEED_PASSWORD_ADMIN")
# audit_logs is never touched: it is append-only, so a demo reset keeps the history of earlier resets.
RESET_COLLECTIONS = [
    "recovery_activities", "recovery_recommendations", "recommendation_decisions", "recovery_cases", "exceptions", "reconciliation_records", "verification_records",
    "ledger_entries", "payment_transactions", "import_jobs", "transaction_sources", "emi_schedule", "loan_accounts", "borrowers", "users",
]


def passwords_from_env() -> dict[str, str]:
    missing = [name for name in PASSWORD_ENV if not os.environ.get(name)]
    if missing:
        raise RuntimeError(f"missing seed password variables: {', '.join(missing)}")
    return {name: os.environ[name] for name in PASSWORD_ENV}


async def reset_demo_data(db, passwords: dict[str, str] | None = None) -> dict[str, int]:
    passwords = passwords or passwords_from_env()
    await ensure_indexes(db)
    org_ids = [d.org_id(d.ORG_A), d.org_id(d.ORG_B)]
    previous = {u["email"]: u["password_hash"] async for u in db.users.find({"organization_id": {"$in": org_ids}}, {"email": 1, "password_hash": 1})}
    built = build_all(passwords, previous)
    validated = {name: [MODELS[name].model_validate(doc).model_dump() for doc in docs] for name, docs in built.items()}
    for name in RESET_COLLECTIONS:
        await db[name].delete_many({"organization_id": {"$in": org_ids}})
    await db.organizations.delete_many({"id": {"$in": org_ids}})
    for name, docs in validated.items():
        if name == "roles":
            for doc in docs:
                await db.roles.replace_one({"id": doc["id"]}, doc, upsert=True)
        else:
            await db[name].insert_many([dict(doc) for doc in docs])
    return {name: len(docs) for name, docs in validated.items() if name not in TENANT_FREE or name == "organizations"}


async def _main() -> None:
    from app.core.database import db

    print(await reset_demo_data(db))


if __name__ == "__main__":
    asyncio.run(_main())
