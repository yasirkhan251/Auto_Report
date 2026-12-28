import logging
import threading
from concurrent.futures import ThreadPoolExecutor
from zoneinfo import ZoneInfo

from apscheduler.schedulers.background import BackgroundScheduler

from config import LOG_DIR, LOG_FILE
from screenshot import capture_all
from whatsapp_sender import send_images

TIMEZONE = "Asia/Kolkata"
SCHEDULE_HOURS = (0, 3, 6, 9, 12, 15, 18, 21)

LOG_DIR.mkdir(parents=True, exist_ok=True)
logging.basicConfig(
    filename=LOG_FILE,
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)

# Run all Playwright sync-API operations on one dedicated, stable thread.
_browser_executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="report-browser")
_cycle_lock = threading.Lock()


def _execute_cycle():
    """Capture and send both FO and IFO reports."""
    logging.info("Starting report cycle")
    try:
        results = capture_all()
        for label, item in results.items():
            logging.info(
                "%s screenshot saved: %s | final URL: %s",
                label,
                item["path"],
                item["final_url"],
            )

        send_images(results)
        logging.info("WhatsApp send actions submitted for FO and IFO")
        print("Update completed: FO and IFO reports submitted to WhatsApp.")
        return True
    except Exception:
        logging.exception("Report cycle failed")
        print("Report failed. Check logs/reporter.log")
        return False


def run_cycle():
    """Serialize scheduled and manual report cycles."""
    if not _cycle_lock.acquire(blocking=False):
        message = "A report cycle is already running; this request was skipped."
        logging.warning(message)
        print(message)
        return False

    try:
        return _browser_executor.submit(_execute_cycle).result()
    finally:
        _cycle_lock.release()


def main():
    scheduler = BackgroundScheduler(timezone=ZoneInfo(TIMEZONE))
    scheduler.add_job(
        run_cycle,
        trigger="cron",
        hour=",".join(str(hour) for hour in SCHEDULE_HOURS),
        minute=0,
        second=0,
        id="scheduled_report",
        max_instances=1,
        coalesce=True,
        misfire_grace_time=300,
    )
    scheduler.start()

    print("=" * 55)
    print("          INSTAWORK AUTO REPORTER")
    print("=" * 55)
    print()
    print("Automatic reporting schedule (IST):")
    for hour in SCHEDULE_HOURS:
        display_hour = hour % 12 or 12
        suffix = "AM" if hour < 12 else "PM"
        print(f"  {display_hour:02d}:00 {suffix}")
    print()
    print("Reporting frequency: Every 3 hours")
    print(f"Timezone: {TIMEZONE}")
    print("Automatic reporting: ENABLED")
    print()
    print("Commands:")
    print("  update  - Send FO and IFO immediately")
    print("  exit    - Stop the reporter")
    print()
    print("=" * 55)

    job = scheduler.get_job("scheduled_report")
    if job and job.next_run_time:
        print(
            "Next automatic update: "
            f"{job.next_run_time.strftime('%d-%m-%Y %I:%M:%S %p %Z')}"
        )

    print("\nWaiting for the next scheduled update...")

    try:
        while True:
            try:
                command = input("\nAuto Reporter> ").strip().lower()
            except EOFError:
                break

            if command == "update":
                run_cycle()
            elif command in {"exit", "quit"}:
                break
            elif command:
                print("Unknown command. Type 'update' or 'exit'.")
    except KeyboardInterrupt:
        print("\nStopping Auto Reporter...")
    finally:
        scheduler.shutdown(wait=True)
        _browser_executor.shutdown(wait=True)
        print("Auto Reporter stopped.")


if __name__ == "__main__":
    main()
