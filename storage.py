import pandas as pd
from sqlalchemy import create_engine
from config import PROCESSED_DIR, SQLITE_PATH
from utils import today

def load_existing():
    files = sorted(PROCESSED_DIR.glob("freecodecamp_articles_*.csv"))
    if not files:
        return pd.DataFrame()
    return pd.concat([pd.read_csv(f) for f in files], ignore_index=True).drop_duplicates(subset=["url"])

def keep_new(df):
    old = load_existing()
    if old.empty or "url" not in old.columns:
        return df
    return df[~df["url"].isin(set(old["url"].dropna()))].reset_index(drop=True)

def save_all(df):
    d = today()
    csv = PROCESSED_DIR / f"freecodecamp_articles_{d}.csv"
    xlsx = PROCESSED_DIR / f"freecodecamp_articles_{d}.xlsx"
    parquet = PROCESSED_DIR / f"freecodecamp_articles_{d}.parquet"

    df.to_csv(csv, index=False, encoding="utf-8")
    df.to_excel(xlsx, index=False)
    df.to_parquet(parquet, index=False)

    engine = create_engine(f"sqlite:///{SQLITE_PATH}")
    df.to_sql("articles", engine, if_exists="append", index=False)

    return {"csv": csv, "excel": xlsx, "parquet": parquet, "sqlite": SQLITE_PATH}

def save_all_selenium(df):
    d = today()
    csv = PROCESSED_DIR / f"freecodecamp_articles_selenium_{d}.csv"

    df.to_csv(csv, index=False, encoding="utf-8")