from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent
DATA_DIR = PROJECT_ROOT / "data"
PROCESSED_DIR = DATA_DIR / "processed"
LOG_DIR = PROJECT_ROOT / "logs"

for p in [DATA_DIR, PROCESSED_DIR, LOG_DIR]:
    p.mkdir(parents=True, exist_ok=True)

RSS_URL = "https://www.freecodecamp.org/news/rss/"
NEWS_URL = "https://www.freecodecamp.org/news/"
MAX_ARTICLES = 30
SQLITE_PATH = DATA_DIR / "freecodecamp.db"
HDFS_TARGET_DIR = "/user/projet_scraping/freecodecamp"

HEADERS = {
    "User-Agent": "Mozilla/5.0 AppleWebKit/537.36 Chrome/123 Safari/537.36",
    "Accept-Language": "en-US,en;q=0.9,fr;q=0.8",
}
