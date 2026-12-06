from datetime import datetime, timezone
from typing import Any, Optional

APPEND_ONLY = frozenset(
    {"verification_records", "reconciliation_records", "recovery_recommendations", "recommendation_decisions", "audit_logs", "payment_transactions", "ledger_entries"}
)


class AppendOnlyError(Exception):
    pass


class TenantRepo:
    """Every read and write is scoped to the organisation taken from the session. There is no delete."""

    def __init__(self, db, organization_id: str):
        if not organization_id:
            raise ValueError("organization_id is required")
        self.db = db
        self.organization_id = organization_id

    def _scope(self, flt: Optional[dict]) -> dict:
        flt = dict(flt or {})
        if flt.get("organization_id", self.organization_id) != self.organization_id:
            raise ValueError("filter names a different organisation")
        flt["organization_id"] = self.organization_id
        return flt

    async def insert(self, collection: str, doc: dict) -> dict:
        if doc.get("organization_id", self.organization_id) != self.organization_id:
            raise ValueError("document belongs to a different organisation")
        stored = {**doc, "organization_id": self.organization_id}
        await self.db[collection].insert_one(dict(stored))
        return stored

    async def find_one(self, collection: str, flt: Optional[dict] = None, projection: Optional[dict] = None) -> Optional[dict]:
        return await self.db[collection].find_one(self._scope(flt), projection or {"_id": 0})

    async def find(self, collection: str, flt: Optional[dict] = None, sort: Optional[list] = None, skip: int = 0, limit: int = 100, projection: Optional[dict] = None) -> list[dict]:
        cursor = self.db[collection].find(self._scope(flt), projection or {"_id": 0})
        if sort:
            cursor = cursor.sort(sort)
        return await cursor.skip(skip).limit(limit).to_list(limit)

    async def count(self, collection: str, flt: Optional[dict] = None) -> int:
        return await self.db[collection].count_documents(self._scope(flt))

    async def update_one(self, collection: str, flt: dict, set_fields: dict[str, Any]) -> bool:
        if collection in APPEND_ONLY:
            raise AppendOnlyError(f"{collection} is append-only")
        if "organization_id" in set_fields:
            raise ValueError("organization_id cannot be changed")
        fields = {**set_fields, "updated_at": datetime.now(timezone.utc)}
        result = await self.db[collection].update_one(self._scope(flt), {"$set": fields})
        return result.matched_count == 1
