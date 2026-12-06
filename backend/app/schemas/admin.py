from pydantic import BaseModel


class SeedResetResponse(BaseModel):
    status: str
    counts: dict[str, int]
