# n8n Workflow Popularity System

Production-ready FastAPI service that aggregates popularity signals for n8n workflows across:
- **YouTube**: views, likes, comments, engagement ratios
- **n8n Forum (Discourse)**: replies, likes, unique contributors, thread views
- **Google Trends**: search interest estimate and 60-day momentum

Includes a daily scheduler (cron-like) and REST API endpoints returning JSON.

## 1) Quickstart

1. Create and activate virtualenv (PowerShell):
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

2. Install dependencies:
   ```powershell
   pip install -r requirements.txt
   ```

3. Configure environment:
   - Copy `env.template` to `.env`
   - Fill in your keys (YouTube required; Discourse optional)
   ```env
   YOUTUBE_API_KEY=YOUR_KEY_HERE
   DISCOURSE_BASE_URL=https://community.n8n.io
   DISCOURSE_API_KEY=           # optional (public search works without)
   DISCOURSE_API_USER=system
   # Scaling knobs (optional):
   KEYWORD_EXPAND_TARGET=1000
   YOUTUBE_MAX_PER_KW=50
   TRENDS_ENABLED=true
   DISCOURSE_MAX_TOPICS_PER_KW=20
   ```

4. Run the API:
   ```powershell
   uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
   ```

5. Test endpoints:
   - GET http://localhost:8000/health
   - GET http://localhost:8000/workflows?platform=YouTube&country=US&limit=50
   - GET http://localhost:8000/stats
   - POST http://localhost:8000/collect/now

Note: On startup, the service collects initial data and schedules a daily refresh at 02:00 UTC.

### Security note
- Never commit `.env` with real keys. Rotate any keys that were shared publicly.

## 2) Project Structure

```
app/
  collectors/
    discourse.py    # Discourse search and metrics
    trends.py       # Google Trends interest + 60d change
    youtube.py      # YouTube search + statistics
  services/
    config.py       # Env and seeds
  main.py           # FastAPI app
  models.py         # Pydantic models
  scheduler.py      # APScheduler daily job
  storage.py        # SQLite-backed store
requirements.txt
.env
README.md
```

## 3) API Contract (example)

```json
{
  "workflow": "Google Sheets → Slack Automation",
  "platform": "YouTube",
  "popularity_metrics": {
    "views": 12500,
    "likes": 630,
    "comments": 88,
    "like_to_view_ratio": 0.05,
    "comment_to_view_ratio": 0.007
  },
  "country": "US"
}
```

Returned by `GET /workflows` with optional filters `platform`, `country`, `limit`, `offset`.

## 4) Data Collection Notes

- YouTube: Uses Search API then Videos API for statistics. Results are duplicated per-country segment (US, IN). For precise country splits, YouTube Analytics would be required (not exposed here).
- Discourse: Uses `search.json`. Public search works without a key, but using an API key improves quotas.
- Google Trends: Uses `pytrends` to estimate interest and 60-day change.

## 5) Expanding To 20,000+ Workflows

This starter returns 50–500 entries depending on API keys and seeds. To reach 20k:
1. Add pagination loops:
   - YouTube: iterate with `nextPageToken` across many pages per keyword.
   - Discourse: paginate `search.json` results (or topic lists by tag/category).
2. Expand keywords aggressively:
   - Use Trends related queries (pytrends.related_queries) to grow seeds weekly.
   - Enumerate n8n nodes/integrations as seeds (Slack, Gmail, Jira, Notion, Airtable, etc.).
3. De-duplicate by normalized title/URL and keep top-N per keyword per day.
4. Persist to a database (PostgreSQL) with unique constraints to handle upserts at scale.

### Expected scale with defaults
- YouTube: up to ~50 videos/keyword × 2 countries
- Forum: up to ~20 topics/keyword × 2 countries
- Google: 1 trend signal/keyword × 2 countries

## 6) Automation (Cron-Ready)

- APScheduler is configured to run daily at 02:00 UTC inside the service.
- For external scheduling:
  - Containerize the app and run a Kubernetes CronJob, or
  - Use Windows Task Scheduler to hit `POST /collect/now` daily.

Example Windows Task Scheduler action (PowerShell):
```powershell
Invoke-RestMethod -Uri http://localhost:8000/collect/now -Method POST | Out-Null
```

### Scaling to ~20k items
- Tune via environment variables (example PowerShell):
```powershell
$env:KEYWORD_EXPAND_TARGET = "300"          # expand seeds to ~300 keywords
$env:YOUTUBE_MAX_PER_KW = "40"              # ~40 videos/kw => ~80 items/kw with 2 countries
$env:DISCOURSE_MAX_TOPICS_PER_KW = "10"     # up to 10 topics per kw
$env:TRENDS_ENABLED = "true"
```
- Then run a collection:
```powershell
uvicorn app.main:app --host 0.0.0.0 --port 8000
# in another shell
Invoke-RestMethod -Uri http://localhost:8000/collect/now -Method POST
```
- Expected order of magnitude (before natural duplicates):
  - YouTube: 300 kw * 40 videos * 2 countries ≈ 24,000
  - Forum: 300 kw * 10 topics * 2 countries ≈ 6,000
  - Trends: 300 kw * 2 countries ≈ 600
  - Total potential ≈ 30,600 (subject to API availability and dedup by similar titles)
- Note: To ensure perfect deduping without overwriting same-titled items from different sources, consider adding an internal source_id per platform (YouTube videoId, forum topic id) in storage.

## 7) Production Hardening Checklist

- Add persistence (PostgreSQL) and indices.
- Implement deduplication keys (YouTube videoId, Discourse topic id, keyword+country for Trends).
- Proper error budgeting, logging, and retries with backoff.
- Secrets via a vault or environment, not committed to VCS.
- Add CORS if calling from browsers.
- Add OpenAPI docs auth if deploying publicly.

## 8) Example API Responses

GET `/workflows?platform=YouTube&country=US&limit=1`
```json
[
  {
    "workflow": "Google Sheets → Slack Automation",
    "platform": "YouTube",
    "popularity_metrics": {
      "views": 12500,
      "likes": 630,
      "comments": 88,
      "like_to_view_ratio": 0.05,
      "comment_to_view_ratio": 0.007
    },
    "country": "US"
  }
]
```

## 9) Troubleshooting

- Empty YouTube results: ensure `YOUTUBE_API_KEY` is valid and quota is available.
- Discourse 429: back off and reduce rate or use API key.
- Trends empty: some keywords lack enough volume; expand seeds.

## 10) Submission Checklist

- [ ] API boots: `uvicorn app.main:app --host 0.0.0.0 --port 8000`
- [ ] Endpoints work: `/health`, `/workflows`, `/stats`, `/collect/now`
- [ ] At least 50 workflows stored with evidence and platform/country segmentation
- [ ] Daily scheduler enabled on startup
- [ ] `.env` present locally (not committed), `env.template` filled for reviewers
- [ ] README updated with setup, run, and scaling guidance

## 11) License

MIT (or as per assignment requirements).