from __future__ import annotations
from typing import List
import requests
from ..models import Workflow, PopularityMetrics
from ..services.config import DISCOURSE_BASE_URL, DISCOURSE_API_KEY, DISCOURSE_API_USER, DEFAULT_COUNTRIES


HEADERS = {
    "Api-Key": DISCOURSE_API_KEY,
    "Api-Username": DISCOURSE_API_USER,
}


def fetch_discourse_workflows(keywords: List[str], max_topics_per_kw: int = 50) -> List[Workflow]:
    workflows: List[Workflow] = []

    for kw in keywords:
        for page in range(1, 5):  # Fetch up to 4 pages per keyword
            try:
                url = f"{DISCOURSE_BASE_URL}/search.json"
                params = {"q": kw, "page": page}
                r = requests.get(url, params=params, headers=HEADERS if DISCOURSE_API_KEY else None, timeout=20)
                r.raise_for_status()
                data = r.json()
                topics = (data.get("topics") or [])[:max_topics_per_kw]

                for t in topics:
                    title = t.get("title") or kw
                    topic_id = t.get("id")
                    posts_count = t.get("posts_count") or 0
                    replies = max(posts_count - 1, 0)
                    like_count = t.get("like_count") or 0
                    views = t.get("views") or 0
                    participants = t.get("participants_count") or 0

                    for country in DEFAULT_COUNTRIES:
                        workflows.append(
                            Workflow(
                                workflow=title,
                                platform="Forum",
                                country=country,
                                source_id=str(topic_id) if topic_id is not None else None,
                                popularity_metrics=PopularityMetrics(
                                    replies=replies,
                                    likes=like_count,
                                    unique_contributors=participants,
                                    thread_views=views,
                                ),
                            )
                        )

                if not data.get("topics"): # Break if no more results
                    break
            except Exception:
                continue
    return workflows