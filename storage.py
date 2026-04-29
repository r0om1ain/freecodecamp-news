import pandas as pd
from config import PROCESSED_DIR
from utils import today

OUTPUT_COLUMNS = [
    "title",
    "url",
    "publication_date",
    "guid",
    "source",
    "author",
    "content",
    "tags",
    "scraped_at",
]


def save_outputs(df):
    if df.empty:
        raise ValueError("Le DataFrame est vide.")

    ordered = df.copy()
    for col in OUTPUT_COLUMNS:
        if col not in ordered.columns:
            ordered[col] = None

    ordered = ordered[OUTPUT_COLUMNS]
    stamp = today()
    csv_path = PROCESSED_DIR / f"freecodecamp_articles_{stamp}.csv"
    xlsx_path = PROCESSED_DIR / f"freecodecamp_articles_{stamp}.xlsx"

    ordered.to_csv(csv_path, index=False, encoding="utf-8")
    ordered.to_excel(xlsx_path, index=False)

    return {"csv": csv_path, "xlsx": xlsx_path}
