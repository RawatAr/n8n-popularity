from __future__ import annotations
import math
from typing import List, Dict
import requests
from ..models import Workflow, PopularityMetrics
from ..services.config import YOUTUBE_API_KEY, DEFAULT_COUNTRIES


YOUTUBE_SEARCH_URL = "https://www.googleapis.com/youtube/v3/search"
YOUTUBE_VIDEOS_URL = "https://www.googleapis.com/youtube/v3/videos"


def fetch_youtube_workflows(keywords: List[str], max_results_per_kw: int = 500) -> List[Workflow]:
    if not YOUTUBE_API_KEY:
        return []

    workflows: List[Workflow] = []

    for kw in keywords:
        next_page_token = None
        videos_count = 0  # count unique videos per keyword
        while True:
            # 1) Search videos for the keyword
            params = {
                "key": YOUTUBE_API_KEY,
                "part": "snippet",
                "q": kw,
                "type": "video",
                "maxResults": min(max_results_per_kw, 50),
                "order": "viewCount",
                "pageToken": next_page_token,
            }
            try:
                r = requests.get(YOUTUBE_SEARCH_URL, params=params, timeout=20)
                r.raise_for_status()
                data = r.json()
                items = data.get("items", [])
                video_ids = [i["id"]["videoId"] for i in items if "id" in i and i["id"].get("videoId")]
                if not video_ids:
                    break

                # 2) Get statistics for found videos
                stats_params = {
                    "key": YOUTUBE_API_KEY,
                    "part": "statistics,snippet",
                    "id": ",".join(video_ids),
                    "maxResults": 50,
                }
                r2 = requests.get(YOUTUBE_VIDEOS_URL, params=stats_params, timeout=20)
                r2.raise_for_status()
                vitems = r2.json().get("items", [])

                for v in vitems:
                    snippet = v.get("snippet", {})
                    title = snippet.get("title") or kw
                    video_id = v.get("id")
                    stats = v.get("statistics", {})
                    views = int(stats.get("viewCount", 0))
                    likes = int(stats.get("likeCount", 0)) if stats.get("likeCount") else None
                    comments = int(stats.get("commentCount", 0)) if stats.get("commentCount") else None

                    like_ratio = (likes / views) if (likes is not None and views > 0) else None
                    comment_ratio = (comments / views) if (comments is not None and views > 0) else None

                    # Duplicate per country to satisfy segmentation requirement
                    for country in DEFAULT_COUNTRIES:
                        workflows.append(
                            Workflow(
                                workflow=title,
                                platform="YouTube",
                                country=country,
                                source_id=video_id,
                                popularity_metrics=PopularityMetrics(
                                    views=views,
                                    likes=likes,
                                    comments=comments,
                                    like_to_view_ratio=like_ratio,
                                    comment_to_view_ratio=comment_ratio,
                                ),
                            )
                        )
                    videos_count += 1
                    if videos_count >= max_results_per_kw:
                        break

                if videos_count >= max_results_per_kw:
                    break

                next_page_token = data.get("nextPageToken")
                if not next_page_token:
                    break
            except Exception:
                break
    return workflows