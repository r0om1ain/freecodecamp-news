import argparse
#from apscheduler.schedulers.blocking import BlockingScheduler

from scraper import scrape_articles_parallel, scrape_home_with_selenium
from storage import keep_new, save_all,save_all_selenium
from hdfs_utils import hdfs_available, upload_to_hdfs
from utils import log_error

def run_pipeline():
    try:
        df = scrape_articles_parallel()
        if df.empty:
            raise ValueError("Aucun article collecté.")

        print(f"Articles collectés : {len(df)}")
        df_new = keep_new(df)

        if df_new.empty:
            print("Aucun nouvel article.")
            return

        paths = save_all(df_new)

        if hdfs_available():
            upload_to_hdfs(paths["parquet"])
        else:
            print("HDFS non disponible localement.")

        selenium_df = scrape_home_with_selenium()
        save_all_selenium(selenium_df)
        print("test")
        print(f"Liens détectés avec Selenium : {len(selenium_df)}")
        print(df_new[["title", "author", "publication_date", "word_count", "url"]].head())
        print(paths)

    except Exception as e:
        log_error("Pipeline failed", e)
        raise

def schedule():
    scheduler = BlockingScheduler(timezone="Europe/Paris")
    scheduler.add_job(run_pipeline, "cron", hour=8, minute=0)
    print("Scheduler lancé : tous les jours à 08:00.")
    scheduler.start()

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["once", "schedule"], default="once")
    args = parser.parse_args()

    if args.mode == "once":
        run_pipeline()
    else:
        schedule()
