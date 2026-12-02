import argparse
import logging
from apscheduler.schedulers.blocking import BlockingScheduler

from config import LOG_DIR, LOG_FILE, SCHEDULE_MINUTE
from screenshot import capture_all

LOG_DIR.mkdir(parents=True, exist_ok=True)
logging.basicConfig(
    filename=LOG_FILE,
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)


def run_cycle():
    logging.info("Starting screenshot cycle")
    try:
        results = capture_all()
        for label, item in results.items():
            logging.info("%s screenshot saved: %s | final URL: %s",
                         label, item["path"], item["final_url"])
        logging.info("Screenshot cycle completed")
    except Exception:
        logging.exception("Screenshot cycle failed")
        print("Screenshot cycle failed. Check logs/reporter.log")


def main():
    parser = argparse.ArgumentParser(
        description="Instawork hourly dashboard screenshot reporter"
    )
    parser.add_argument("--once", action="store_true",
                        help="Capture both dashboards once, then exit")
    args = parser.parse_args()
    if args.once:
        run_cycle()
        return

    scheduler = BlockingScheduler()
    run_cycle()
    scheduler.add_job(run_cycle, "cron", minute=SCHEDULE_MINUTE,
                      id="hourly_capture", max_instances=1, coalesce=True)
    print("Hourly screenshot scheduler running. Keep this PC awake and online. Ctrl+C to stop.")
    try:
        scheduler.start()
    except (KeyboardInterrupt, SystemExit):
        print("Scheduler stopped.")


if __name__ == "__main__":
    main()
