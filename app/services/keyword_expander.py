from __future__ import annotations
from typing import List, Set
from pytrends.request import TrendReq

# Static list of common n8n nodes/integrations to ensure breadth
N8N_INTEGRATIONS = [
    "slack", "gmail", "google sheets", "google drive", "google calendar",
    "notion", "airtable", "discord", "telegram", "whatsapp", "twilio", "stripe",
    "shopify", "jira", "github", "gitlab", "bitbucket", "asana", "clickup",
    "monday.com", "salesforce", "zendesk", "intercom", "hubspot", "pipedrive",
    "mysql", "postgresql", "mongodb", "redis", "kafka", "rabbitmq",
    "webhook", "api", "http request", "webscraping", "rss",
    "openai", "anthropic", "google gemini", "cohere", "llm",
]

BASE_PATTERNS = [
    "n8n {term}",
    "n8n {term} workflow",
    "{term} automation n8n",
    "n8n tutorial {term}",
    "how to {term} in n8n",
]


def expand_keywords_with_trends(seeds: List[str], target_count: int = 1000) -> List[str]:
    """
    Expand keywords using Google Trends related queries and static integration list.
    Keeps unique, lowercased phrases and returns up to target_count.
    """
    uniq: Set[str] = set(k.strip().lower() for k in seeds if k.strip())

    # 1) Add patterned phrases for n8n integrations
    for term in N8N_INTEGRATIONS:
        for pat in BASE_PATTERNS:
            uniq.add(pat.format(term=term))

    # 2) Use pytrends to fetch related queries for each seed
    try:
        pytrends = TrendReq(hl="en-US", tz=360)
        # Batch seeds to avoid errors
        batch = []
        for s in seeds:
            s = s.strip()
            if not s:
                continue
            batch.append(s)
            if len(batch) == 5:
                _related_into_set(pytrends, batch, uniq)
                batch = []
        if batch:
            _related_into_set(pytrends, batch, uniq)
    except Exception:
        # If Trends fails, we still keep static expansions
        pass

    # Normalize and cap
    out = sorted(uniq)
    if len(out) > target_count:
        out = out[:target_count]
    return out


def _related_into_set(pytrends: TrendReq, terms: List[str], uniq: Set[str]) -> None:
    try:
        pytrends.build_payload(terms, timeframe="today 12-m", geo="")
        related = pytrends.related_queries()
        for term, payload in related.items():
            if not payload:
                continue
            for key in ("top", "rising"):
                df = payload.get(key)
                if df is None or df.empty:
                    continue
                for q in df["query"].tolist():
                    q = str(q).strip().lower()
                    if not q:
                        continue
                    # bias toward n8n phrasing
                    uniq.add(f"n8n {q}")
                    uniq.add(q)
    except Exception:
        # swallow batch errors
        return