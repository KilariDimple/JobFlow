from datetime import datetime
from typing import Optional
from pydantic import BaseModel


class JobListingOut(BaseModel):
    id: int
    source_platform: str
    title: str
    company: str
    location: Optional[str] = None
    description: str
    posted_at: Optional[datetime] = None
    apply_url: str
    experience_level: Optional[str] = None
    field_tags: Optional[list[str]] = None
    remote: bool
    fetched_at: datetime

    model_config = {"from_attributes": True}


class JobsResponse(BaseModel):
    total: int
    page: int
    limit: int
    jobs: list[JobListingOut]
