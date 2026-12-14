import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class ProjectCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    key: str = Field(..., pattern=r"^[A-Z]{2,10}$")
    description: Optional[str] = None


class ProjectResponse(BaseModel):
    id: uuid.UUID
    name: str
    key: str
    description: Optional[str]
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)