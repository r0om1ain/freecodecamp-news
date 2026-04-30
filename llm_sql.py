import re
import sqlite3
from pathlib import Path

import pandas as pd
import requests

from config import (
    OLLAMA_BASE_URL,
    OLLAMA_MAX_CONTENT_CHARS,
    OLLAMA_MODEL,
    OLLAMA_TIMEOUT_SECONDS,
    SQLITE_DB_PATH,
    SQLITE_TABLE_NAME,
)
from utils import clean_text, log_error, now_iso

REQUIRED_COLUMNS = [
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


def _safe_table_name(table_name):
    if not re.match(r"^[A-Za-z_][A-Za-z0-9_]*$", table_name):
        raise ValueError(f"Nom de table SQL invalide: {table_name}")
    return table_name


def _normalize_text(value):
    if pd.isna(value):
        return None
    return clean_text(value)


def load_articles_xlsx(xlsx_path):
    df = pd.read_excel(xlsx_path)
    missing = [col for col in REQUIRED_COLUMNS if col not in df.columns]
    if missing:
        raise ValueError(f"Colonnes manquantes dans le xlsx: {missing}")

    normalized = df[REQUIRED_COLUMNS].copy()
    for column in REQUIRED_COLUMNS:
        normalized[column] = normalized[column].map(_normalize_text)
    return normalized


def _build_summary_prompt(article):
    content = article.get("content") or ""
    clipped_content = content[:OLLAMA_MAX_CONTENT_CHARS]

    return (
        "Tu es un analyste technique.\n"
        "Resume l'article en francais clair, en 4 phrases maximum.\n"
        "Concentre-toi sur: objectif, approche, outils, resultat.\n"
        "Ne fais pas de liste a puces.\n\n"
        f"Titre: {article.get('title') or ''}\n"
        f"Auteur: {article.get('author') or ''}\n"
        f"Date: {article.get('publication_date') or ''}\n"
        f"Tags: {article.get('tags') or ''}\n"
        f"URL: {article.get('url') or ''}\n\n"
        "Contenu:\n"
        f"{clipped_content}"
    )


def _call_ollama(prompt, model=OLLAMA_MODEL, base_url=OLLAMA_BASE_URL, timeout=OLLAMA_TIMEOUT_SECONDS):
    endpoint = f"{base_url.rstrip('/')}/api/generate"
    payload = {
        "model": model,
        "prompt": prompt,
        "stream": False,
        "options": {
            "temperature": 0.2,
        },
    }

    response = requests.post(endpoint, json=payload, timeout=timeout)
    response.raise_for_status()
    body = response.json()

    summary = clean_text(body.get("response"))
    if not summary:
        raise ValueError("Ollama a retourne une reponse vide.")
    return summary


def _list_ollama_models(base_url=OLLAMA_BASE_URL, timeout=OLLAMA_TIMEOUT_SECONDS):
    endpoint = f"{base_url.rstrip('/')}/api/tags"
    response = requests.get(endpoint, timeout=timeout)
    response.raise_for_status()
    body = response.json()
    return [row.get("name") for row in body.get("models", []) if row.get("name")]


def _resolve_model(requested_model, base_url=OLLAMA_BASE_URL, timeout=OLLAMA_TIMEOUT_SECONDS):
    try:
        available = _list_ollama_models(base_url=base_url, timeout=timeout)
    except Exception:
        return requested_model

    if not available:
        return requested_model

    if requested_model in available:
        return requested_model

    return available[0]


def summarize_articles(df, model=OLLAMA_MODEL):
    rows = []

    for index, article in df.iterrows():
        status = "ok"
        error_text = None
        summary = None

        try:
            prompt = _build_summary_prompt(article)
            summary = _call_ollama(prompt, model=model)
        except Exception as error:
            status = "error"
            error_text = clean_text(str(error))
            log_error(f"Ollama summary failed for row {index} ({article.get('url')})", error)

        rows.append(
            {
                "url": article.get("url"),
                "title": article.get("title"),
                "publication_date": article.get("publication_date"),
                "guid": article.get("guid"),
                "source": article.get("source"),
                "author": article.get("author"),
                "content": article.get("content"),
                "tags": article.get("tags"),
                "scraped_at": article.get("scraped_at"),
                "summary": summary,
                "summary_model": model,
                "summary_created_at": now_iso(),
                "summary_status": status,
                "summary_error": error_text,
                "ingested_at": now_iso(),
            }
        )

    return rows


def _create_table_if_needed(conn, table_name):
    safe_table_name = _safe_table_name(table_name)
    conn.execute(
        f"""
        CREATE TABLE IF NOT EXISTS {safe_table_name} (
            url TEXT PRIMARY KEY,
            title TEXT,
            publication_date TEXT,
            guid TEXT,
            source TEXT,
            author TEXT,
            content TEXT,
            tags TEXT,
            scraped_at TEXT,
            summary TEXT,
            summary_model TEXT,
            summary_created_at TEXT,
            summary_status TEXT,
            summary_error TEXT,
            ingested_at TEXT
        )
        """
    )


def _upsert_rows(conn, table_name, rows):
    safe_table_name = _safe_table_name(table_name)
    conn.executemany(
        f"""
        INSERT INTO {safe_table_name} (
            url, title, publication_date, guid, source, author, content, tags, scraped_at,
            summary, summary_model, summary_created_at, summary_status, summary_error, ingested_at
        )
        VALUES (
            :url, :title, :publication_date, :guid, :source, :author, :content, :tags, :scraped_at,
            :summary, :summary_model, :summary_created_at, :summary_status, :summary_error, :ingested_at
        )
        ON CONFLICT(url) DO UPDATE SET
            title = excluded.title,
            publication_date = excluded.publication_date,
            guid = excluded.guid,
            source = excluded.source,
            author = excluded.author,
            content = excluded.content,
            tags = excluded.tags,
            scraped_at = excluded.scraped_at,
            summary = excluded.summary,
            summary_model = excluded.summary_model,
            summary_created_at = excluded.summary_created_at,
            summary_status = excluded.summary_status,
            summary_error = excluded.summary_error,
            ingested_at = excluded.ingested_at
        """,
        rows,
    )


def summarize_xlsx_to_sql(
    xlsx_path,
    db_path=SQLITE_DB_PATH,
    table_name=SQLITE_TABLE_NAME,
    model=OLLAMA_MODEL,
):
    source_path = Path(xlsx_path)
    if not source_path.exists():
        raise FileNotFoundError(f"Fichier xlsx introuvable: {source_path}")

    df = load_articles_xlsx(source_path)
    resolved_model = _resolve_model(model)
    rows = summarize_articles(df, model=resolved_model)

    db_target = Path(db_path)
    ok_count = sum(1 for row in rows if row["summary_status"] == "ok")
    error_count = len(rows) - ok_count

    with sqlite3.connect(db_target) as conn:
        _create_table_if_needed(conn, table_name)
        _upsert_rows(conn, table_name, rows)
        conn.commit()

    return {
        "xlsx": source_path,
        "db": db_target,
        "table": table_name,
        "total_articles": len(rows),
        "summaries_ok": ok_count,
        "summaries_error": error_count,
        "model_requested": model,
        "model_used": resolved_model,
    }
