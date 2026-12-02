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
    """Run one complete report cycle (currently captures FO and IFO screenshots)."""
    logging.info("Starting screenshot cycle")
    try:
        results = capture_all()
        for label, item in results.items():
            logging.info(
                "%s screenshot saved: %s | final URL: %s",
                label, item["path"], item["final_url"]
            )
        logging.info("Screenshot cycle completed")
        print("Update capture completed successfully.")
        return True
    except Exception:
        logging.exception("Screenshot cycle failed")
        print("Screenshot cycle failed. Check logs/reporter.log")
        return False


def main():
    parser = argparse.ArgumentParser(
        description="Instawork hourly dashboard screenshot reporter"
    )
    parser.add_argument(
        "command",
        nargs="?",
        choices=["update"],
        help="Capture both dashboards immediately (manual update)",
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Capture both dashboards once, then exit (legacy alias)",
    )
    args = parser.parse_args()

    if args.command == "update" or args.once:
        run_cycle()
        return

    scheduler = BlockingScheduler()
    scheduler.add_job(
        run_cycle,
        "cron",
        minute=SCHEDULE_MINUTE,
        id="hourly_capture",
        max_instances=1,
        coalesce=True,
    )
    print(
        "Hourly screenshot scheduler running. "
        "It will also capture once immediately. Keep this PC awake and online. Ctrl+C to stop."
    )
    run_cycle()
    try:
        scheduler.start()
    except (KeyboardInterrupt, SystemExit):
        print("Scheduler stopped.")


if __name__ == "__main__":
    main()
