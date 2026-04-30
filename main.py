import argparse
from pathlib import Path

from apscheduler.schedulers.blocking import BlockingScheduler

from config import (
    MAX_ARTICLES,
    OLLAMA_MODEL,
    PROCESSED_DIR,
    SCHEDULE_HOUR,
    SCHEDULE_MINUTE,
    TIMEZONE,
)
from llm_sql import summarize_xlsx_to_sql
from scraper import scrape_latest_articles
from storage import save_outputs
from utils import log_error


def run_pipeline(max_articles=MAX_ARTICLES, ollama_model=OLLAMA_MODEL, skip_llm=False):
    try:
        df = scrape_latest_articles(max_articles=max_articles)
        if df.empty:
            raise ValueError("Aucun article collecte.")

        paths = save_outputs(df)
        print(f"Articles collectes : {len(df)}")
        print(df[["title", "author", "publication_date", "url"]].head())
        print(paths)

        if not skip_llm:
            llm_result = summarize_xlsx_to_sql(paths["xlsx"], model=ollama_model)
            print("Resume LLM + SQL termines:")
            print(llm_result)
    except Exception as error:
        log_error("Pipeline failed", error)
        raise


def schedule(max_articles=MAX_ARTICLES, ollama_model=OLLAMA_MODEL, skip_llm=False):
    scheduler = BlockingScheduler(timezone=TIMEZONE)
    scheduler.add_job(
        run_pipeline,
        "cron",
        hour=SCHEDULE_HOUR,
        minute=SCHEDULE_MINUTE,
        kwargs={
            "max_articles": max_articles,
            "ollama_model": ollama_model,
            "skip_llm": skip_llm,
        },
    )
    print(
        f"Scheduler lance : tous les jours a "
        f"{SCHEDULE_HOUR:02d}:{SCHEDULE_MINUTE:02d} ({TIMEZONE})."
    )
    scheduler.start()


def _latest_xlsx_path():
    files = sorted(PROCESSED_DIR.glob("freecodecamp_articles_*.xlsx"))
    if not files:
        raise FileNotFoundError("Aucun xlsx trouve dans data/processed.")
    return files[-1]


def run_summary_only(xlsx_path=None, ollama_model=OLLAMA_MODEL):
    target = Path(xlsx_path) if xlsx_path else _latest_xlsx_path()
    llm_result = summarize_xlsx_to_sql(target, model=ollama_model)
    print("Resume LLM + SQL termines:")
    print(llm_result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--mode",
        choices=["once", "schedule", "summarize"],
        default="schedule",
    )
    parser.add_argument("--max-articles", type=int, default=MAX_ARTICLES)
    parser.add_argument("--ollama-model", default=OLLAMA_MODEL)
    parser.add_argument("--skip-llm", action="store_true")
    parser.add_argument("--xlsx-path")
    args = parser.parse_args()

    if args.mode == "once":
        run_pipeline(
            max_articles=args.max_articles,
            ollama_model=args.ollama_model,
            skip_llm=args.skip_llm,
        )
    elif args.mode == "summarize":
        run_summary_only(
            xlsx_path=args.xlsx_path,
            ollama_model=args.ollama_model,
        )
    else:
        schedule(
            max_articles=args.max_articles,
            ollama_model=args.ollama_model,
            skip_llm=args.skip_llm,
        )
