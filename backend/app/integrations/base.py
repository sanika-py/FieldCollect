from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Optional


@dataclass(frozen=True)
class FetchedRecord:
    raw: dict[str, Any]
    simulated: bool


class SourceAdapter(ABC):
    """A payment source. Real bank or gateway adapters would implement the same interface."""

    source_code: str
    is_simulated: bool

    @abstractmethod
    async def fetch(self, since: Optional[datetime] = None) -> list[FetchedRecord]:
        """Return the raw records the source reports after `since`, untouched."""
