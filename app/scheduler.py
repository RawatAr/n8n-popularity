from __future__ import annotations
from typing import List
from apscheduler.schedulers.background import BackgroundScheduler
from .storage import store
from .services.config import (
    SEED_KEYWORDS,
    KEYWORD_EXPAND_TARGET,
    YOUTUBE_MAX_PER_KW,
    TRENDS_ENABLED,
    DISCOURSE_MAX_TOPICS_PER_KW,
)
from .services.keyword_expander import expand_keywords_with_trends
from .collectors.youtube import fetch_youtube_workflows
from .collectors.discourse import fetch_discourse_workflows
from .collectors.trends import fetch_trends_workflows


scheduler = BackgroundScheduler()


def run_collection_once(keywords: List[str] | None = None) -> int:
    # 1) Expand seeds to a large keyword list (aim via env)
    base = keywords or SEED_KEYWORDS
    expanded = expand_keywords_with_trends(base, target_count=KEYWORD_EXPAND_TARGET)

    # 2) Collect per source with caps
    yt = fetch_youtube_workflows(expanded, max_results_per_kw=YOUTUBE_MAX_PER_KW)
    dc = fetch_discourse_workflows(expanded, max_topics_per_kw=DISCOURSE_MAX_TOPICS_PER_KW)
    gt = fetch_trends_workflows(expanded) if TRENDS_ENABLED else []

    added = store.upsert_bulk(yt + dc + gt)
    return added


def start_scheduler() -> None:
    # Daily job at 02:00 UTC
    scheduler.add_job(run_collection_once, "cron", hour=2, minute=0, id="daily_collection")
    scheduler.start()


def stop_scheduler() -> None:
    if scheduler.running:
        scheduler.shutdown(wait=False)