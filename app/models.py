from __future__ import annotations
from typing import Optional, Literal, Dict, Any
from pydantic import BaseModel, Field
from datetime import datetime

Platform = Literal["YouTube", "Forum", "Google"]
Country = Literal["US", "IN"]


class PopularityMetrics(BaseModel):
    # YouTube metrics
    views: Optional[int] = None
    likes: Optional[int] = None
    comments: Optional[int] = None
    like_to_view_ratio: Optional[float] = None
    comment_to_view_ratio: Optional[float] = None

    # Discourse metrics
    replies: Optional[int] = None
    unique_contributors: Optional[int] = None
    thread_views: Optional[int] = None

    # Google Trends metrics
    search_volume: Optional[int] = None
    change_60d: Optional[float] = None


class Workflow(BaseModel):
    workflow: str
    platform: Platform
    country: Country
    # Hidden in API responses; used for de-duplication per platform item
    source_id: Optional[str] = Field(default=None, exclude=True)
    popularity_metrics: PopularityMetrics = Field(..., alias="popularity_metrics")
    created_at: datetime = Field(default_factory=datetime.utcnow)

    class Config:
        populate_by_name = True
        json_encoders = {datetime: lambda dt: dt.isoformat()}


class QueryFilters(BaseModel):
    platform: Optional[Platform] = None
    country: Optional[Country] = None
    limit: int = 100
    offset: int = 0


class SummaryStats(BaseModel):
    total: int
    by_platform: Dict[str, int]
    by_country: Dict[str, int]