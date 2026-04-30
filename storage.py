from datetime import datetime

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

EXCEL_CELL_LIMIT = 32767
EXCEL_TRUNCATION_SUFFIX = " [TRUNCATED_FOR_EXCEL]"


def _truncate_for_excel(value):
    if not isinstance(value, str):
        return value

    if len(value) <= EXCEL_CELL_LIMIT:
        return value

    keep = EXCEL_CELL_LIMIT - len(EXCEL_TRUNCATION_SUFFIX)
    if keep <= 0:
        return value[:EXCEL_CELL_LIMIT]
    return f"{value[:keep]}{EXCEL_TRUNCATION_SUFFIX}"


def _excel_safe_dataframe(df):
    safe = df.copy()
    text_columns = safe.select_dtypes(include=["object", "string"]).columns
    for column in text_columns:
        safe[column] = safe[column].map(_truncate_for_excel)
    return safe


def _fallback_export_path(path):
    stamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    candidate = path.with_name(f"{path.stem}_{stamp}{path.suffix}")
    index = 1
    while candidate.exists():
        candidate = path.with_name(f"{path.stem}_{stamp}_{index}{path.suffix}")
        index += 1
    return candidate


def _write_with_fallback(write_fn, preferred_path):
    try:
        write_fn(preferred_path)
        return preferred_path
    except PermissionError:
        fallback = _fallback_export_path(preferred_path)
        write_fn(fallback)
        return fallback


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

    csv_written = _write_with_fallback(
        lambda path: ordered.to_csv(path, index=False, encoding="utf-8"),
        csv_path,
    )

    excel_safe = _excel_safe_dataframe(ordered)
    xlsx_written = _write_with_fallback(
        lambda path: excel_safe.to_excel(path, index=False),
        xlsx_path,
    )

    return {"csv": csv_written, "xlsx": xlsx_written}
