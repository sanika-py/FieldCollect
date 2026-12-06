import csv
import io
import json
from datetime import datetime, timezone
from typing import Any, Optional

from app.integrations.base import FetchedRecord, SourceAdapter

MAX_RECORDS = 5000
SUPPORTED_EXTENSIONS = (".csv", ".json")


class FileFormatError(ValueError):
    pass


def _parse_json(text: str) -> list[Any]:
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise FileFormatError(f"The file is not valid JSON ({exc.msg}, line {exc.lineno}).") from exc
    except RecursionError as exc:
        raise FileFormatError("The JSON file is nested too deeply.") from exc
    rows = data.get("records") if isinstance(data, dict) else data
    if not isinstance(rows, list):
        raise FileFormatError('A JSON file must be a list of records or {"records": [...]}.')
    return rows


def _parse_csv(text: str) -> list[Any]:
    reader = csv.DictReader(io.StringIO(text), restkey="_extra_columns")
    if not reader.fieldnames:
        raise FileFormatError("The CSV file has no header row.")
    reader.fieldnames = [(name or "").strip() for name in reader.fieldnames]
    return [dict(row) for row in reader]


def _txn_at(raw: Any) -> Optional[datetime]:
    try:
        value = datetime.fromisoformat(str(raw.get("txn_at", "")).strip().replace("Z", "+00:00"))
    except (ValueError, AttributeError):
        return None
    return value if value.tzinfo else None


class SampleFileAdapter(SourceAdapter):
    """Reads an uploaded CSV or JSON sample file. Every record is marked simulated; this is not a bank API."""

    is_simulated = True

    def __init__(self, source_code: str, filename: str, content: bytes):
        self.source_code, self.filename, self.content = source_code, filename, content

    def parse(self) -> list[Any]:
        name = self.filename.lower()
        if not name.endswith(SUPPORTED_EXTENSIONS):
            raise FileFormatError("Only .csv and .json files are accepted.")
        try:
            text = self.content.decode("utf-8-sig")
        except UnicodeDecodeError as exc:
            raise FileFormatError("The file is not UTF-8 text.") from exc
        rows = _parse_json(text) if name.endswith(".json") else _parse_csv(text)
        if not rows:
            raise FileFormatError("The file contains no records.")
        if len(rows) > MAX_RECORDS:
            raise FileFormatError(f"The file has more than {MAX_RECORDS} records.")
        return rows

    async def fetch(self, since: Optional[datetime] = None) -> list[FetchedRecord]:
        rows = self.parse()
        if since is not None:
            since = since if since.tzinfo else since.replace(tzinfo=timezone.utc)
            rows = [r for r in rows if not isinstance(r, dict) or (_txn_at(r) or datetime.max.replace(tzinfo=timezone.utc)) > since]
        return [FetchedRecord(raw=r, simulated=True) for r in rows]
