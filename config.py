from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent
DATA_DIR = PROJECT_ROOT / "data"
PROCESSED_DIR = DATA_DIR / "processed"
LOG_DIR = PROJECT_ROOT / "logs"

for p in [DATA_DIR, PROCESSED_DIR, LOG_DIR]:
    p.mkdir(parents=True, exist_ok=True)

NEWS_URL = "https://www.freecodecamp.org/news/"
MAX_ARTICLES = 25
SCHEDULE_HOUR = 8
SCHEDULE_MINUTE = 0
TIMEZONE = "Europe/Paris"

OLLAMA_BASE_URL = "http://127.0.0.1:11434"
OLLAMA_MODEL = "llama3.1:8b"
OLLAMA_TIMEOUT_SECONDS = 180
OLLAMA_MAX_CONTENT_CHARS = 10000

SQLITE_DB_PATH = DATA_DIR / "freecodecamp_articles.db"
SQLITE_TABLE_NAME = "articles_summaries"

HEADERS = {
    "User-Agent": "Mozilla/5.0 AppleWebKit/537.36 Chrome/123 Safari/537.36",
    "Accept-Language": "en-US,en;q=0.9,fr;q=0.8",
}
