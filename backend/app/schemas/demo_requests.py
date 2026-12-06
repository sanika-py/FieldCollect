from typing import Literal, Optional

from pydantic import BaseModel, EmailStr, Field, field_validator

DemoRole = Literal["LENDING_OPERATIONS", "COLLECTIONS_MANAGER", "FIELD_RECOVERY", "OTHER"]


class DemoRequestIn(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    email: EmailStr
    organization: str = Field(min_length=2, max_length=120)
    role: DemoRole
    message: Optional[str] = Field(default=None, max_length=1000)
    consent: bool
    website: Optional[str] = Field(default=None, max_length=200)

    @field_validator("name", "organization", "message", mode="before")
    @classmethod
    def _strip(cls, v):
        return v.strip() if isinstance(v, str) else v


class DemoRequestOut(BaseModel):
    id: str
    name: str
    email: str
    organization: str
    role: str
    message: Optional[str] = None
    email_status: str
    created_at: str


class DemoRequestAck(BaseModel):
    status: str
    id: str
