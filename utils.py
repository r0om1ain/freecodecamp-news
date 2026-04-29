import re, logging
from datetime import datetime
from config import LOG_DIR

logging.basicConfig(
    filename=LOG_DIR / "anomalies.log",
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

def clean_text(x):
    if x is None:
        return None
    return re.sub(r"\s+", " ", str(x)).strip()

def today():
    return datetime.now().strftime("%Y-%m-%d")

def now_iso():
    return datetime.now().isoformat(timespec="seconds")

def log_error(ctx, err):
    logging.exception(f"{ctx} | {err}")
