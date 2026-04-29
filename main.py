import argparse

from apscheduler.schedulers.blocking import BlockingScheduler

from config import MAX_ARTICLES, SCHEDULE_HOUR, SCHEDULE_MINUTE, TIMEZONE
from scraper import scrape_latest_articles
from storage import save_outputs
from utils import log_error


def run_pipeline(max_articles=MAX_ARTICLES):
    try:
        df = scrape_latest_articles(max_articles=max_articles)
        if df.empty:
            raise ValueError("Aucun article collecte.")

        paths = save_outputs(df)
        print(f"Articles collectes : {len(df)}")
        print(df[["title", "author", "publication_date", "url"]].head())
        print(paths)
    except Exception as error:
        log_error("Pipeline failed", error)
        raise


def schedule(max_articles=MAX_ARTICLES):
    scheduler = BlockingScheduler(timezone=TIMEZONE)
    scheduler.add_job(
        run_pipeline,
        "cron",
        hour=SCHEDULE_HOUR,
        minute=SCHEDULE_MINUTE,
        kwargs={"max_articles": max_articles},
    )
    print(
        f"Scheduler lance : tous les jours a "
        f"{SCHEDULE_HOUR:02d}:{SCHEDULE_MINUTE:02d} ({TIMEZONE})."
    )
    scheduler.start()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["once", "schedule"], default="schedule")
    parser.add_argument("--max-articles", type=int, default=MAX_ARTICLES)
    args = parser.parse_args()

    if args.mode == "once":
        run_pipeline(max_articles=args.max_articles)
    else:
        schedule(max_articles=args.max_articles)
