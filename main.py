import argparse
import logging
from apscheduler.schedulers.blocking import BlockingScheduler

from config import LOG_DIR, LOG_FILE, SCHEDULE_MINUTE
from screenshot import capture_all
from whatsapp_sender import send_images

LOG_DIR.mkdir(parents=True, exist_ok=True)
logging.basicConfig(
    filename=LOG_FILE,
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)


def run_cycle():
    """Capture FO and IFO, then submit both screenshots to WhatsApp."""
    logging.info("Starting report cycle")
    try:
        results = capture_all()
        for label, item in results.items():
            logging.info(
                "%s screenshot saved: %s | final URL: %s",
                label, item["path"], item["final_url"]
            )

        send_images(results)
        logging.info("WhatsApp send action submitted for FO and IFO screenshots")
        print("Update cycle completed: screenshots captured and WhatsApp send submitted.")
        return True
    except Exception:
        logging.exception("Report cycle failed")
        print("Report cycle failed. Check logs/reporter.log")
        return False


def main():
    parser = argparse.ArgumentParser(
        description="Instawork hourly dashboard screenshot and WhatsApp reporter"
    )
    parser.add_argument(
        "command",
        nargs="?",
        choices=["update"],
        help="Capture both dashboards and send the update immediately",
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Run one complete capture-and-send cycle, then exit (legacy alias)",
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
        id="hourly_report",
        max_instances=1,
        coalesce=True,
    )
    print(
        "Hourly capture + WhatsApp scheduler running. "
        "It also runs once immediately. Keep this PC awake, unlocked, and online. Ctrl+C to stop."
    )
    run_cycle()
    try:
        scheduler.start()
    except (KeyboardInterrupt, SystemExit):
        print("Scheduler stopped.")


if __name__ == "__main__":
    main()
