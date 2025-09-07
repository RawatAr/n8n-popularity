import os
from dotenv import load_dotenv

load_dotenv()

YOUTUBE_API_KEY = os.getenv("YOUTUBE_API_KEY", "")
DISCOURSE_BASE_URL = os.getenv("DISCOURSE_BASE_URL", "https://community.n8n.io")
DISCOURSE_API_KEY = os.getenv("DISCOURSE_API_KEY", "")
DISCOURSE_API_USER = os.getenv("DISCOURSE_API_USER", "system")
DEFAULT_COUNTRIES = ["US", "IN"]

# Scaling knobs (can be tuned via env)
KEYWORD_EXPAND_TARGET = int(os.getenv("KEYWORD_EXPAND_TARGET", "1000"))
YOUTUBE_MAX_PER_KW = int(os.getenv("YOUTUBE_MAX_PER_KW", "50"))
TRENDS_ENABLED = os.getenv("TRENDS_ENABLED", "true").lower() == "true"
DISCOURSE_MAX_TOPICS_PER_KW = int(os.getenv("DISCOURSE_MAX_TOPICS_PER_KW", "20"))

# Seed keywords to expand via Google Trends and YouTube search
SEED_KEYWORDS = [
    "n8n automation",
    "n8n workflow",
    "n8n google sheets",
    "n8n slack integration",
    "n8n whatsapp",
    "n8n gmail",
    "n8n jira",
    "n8n notion",
    "n8n airtable",
    "n8n twilio",
    "n8n discord",
    "n8n telegram",
    "n8n salesforce",
    "n8n zendesk",
    "n8n stripe",
    "n8n shopify",
    "n8n webhooks",
    "n8n API",
    "n8n tutorial",
    "n8n guide",
    "n8n github",
    "n8n gitlab",
    "n8n bitbucket",
    "n8n asana",
    "n8n clickup",
    "n8n monday.com",
    "n8n intercom",
    "n8n hubspot",
    "n8n pipedrive",
    "n8n mysql",
    "n8n postgresql",
    "n8n mongodb",
    "n8n redis",
    "n8n kafka",
    "n8n rabbitmq",
    "n8n webscraping",
    "n8n rss",
    "n8n openai",
    "n8n anthropic",
    "n8n google gemini",
    "n8n cohere",
    "n8n llm",
    "n8n ai",
    "n8n machine learning",
    "n8n data processing",
    "n8n etl",
    "n8n data pipeline",
    "n8n monitoring",
    "n8n alerting",
    "n8n notification"
]