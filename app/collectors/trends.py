from __future__ import annotations
from typing import List
from pytrends.request import TrendReq
from ..models import Workflow, PopularityMetrics
from ..services.config import DEFAULT_COUNTRIES


def fetch_trends_workflows(keywords: List[str]) -> List[Workflow]:
    # Uses Google Trends to estimate recent interest and change
    workflows: List[Workflow] = []
    pytrends = TrendReq(hl='en-US', tz=360)

    # Compute 60-day change by comparing last 30d vs previous 30d
    for kw in keywords:
        try:
            for country in DEFAULT_COUNTRIES:
                geo = 'US' if country == 'US' else 'IN'
                pytrends.build_payload([kw], timeframe='today 3-m', geo=geo)
                df = pytrends.interest_over_time()
                if df.empty:
                    continue
                series = df[kw]
                last60 = series[-60:]
                if len(last60) < 60:
                    # fallback to all available
                    last60 = series
                split = len(last60) // 2
                first = last60[:split].mean() if split > 0 else 0
                second = last60[split:].mean() if split > 0 else 0
                change = ((second - first) / first) if first > 0 else None
                # Approximate search volume as scaled average of recent interest
                search_volume = int(series[-30:].mean() * 100)

                workflows.append(
                    Workflow(
                        workflow=kw,
                        platform="Google",
                        country=country,
                        source_id=f"{kw.lower()}",
                        popularity_metrics=PopularityMetrics(
                            search_volume=search_volume,
                            change_60d=change,
                        ),
                    )
                )
        except Exception:
            # Ignore a single keyword failure to keep the pipeline resilient
            continue

    return workflows