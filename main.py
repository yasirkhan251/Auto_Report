import logging
import threading
from concurrent.futures import ThreadPoolExecutor

from apscheduler.schedulers.background import BackgroundScheduler

from config import LOG_DIR, LOG_FILE, SCHEDULE_MINUTE
from screenshot import capture_all
from whatsapp_sender import send_images

LOG_DIR.mkdir(parents=True, exist_ok=True)
logging.basicConfig(
    filename=LOG_FILE,
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)

# Run every Playwright sync-API operation on one dedicated, stable thread.
# This avoids creating/stopping Playwright from different scheduler/terminal threads.
_browser_executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="report-browser")
_cycle_lock = threading.Lock()


def _execute_cycle():
    """Actual report work; always executed on the dedicated worker thread."""
    logging.info("Starting report cycle")
    try:
        results = capture_all()
        for label, item in results.items():
            logging.info(
                "%s screenshot saved: %s | final URL: %s",
                label, item["path"], item["final_url"]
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
    """Serialize manual/hourly cycles and execute browser work on one thread."""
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
    scheduler = BackgroundScheduler()
    scheduler.add_job(
        run_cycle,
        "cron",
        minute=SCHEDULE_MINUTE,
        id="hourly_report",
        max_instances=1,
        coalesce=True,
    )
    scheduler.start()

    job = scheduler.get_job("hourly_report")
    next_run = job.next_run_time if job else None

    print("Instawork Auto Reporter is running.")
    print("Automatic reports are scheduled for every hour at minute 00.")
    if next_run:
        print(f"Next automatic report: {next_run.astimezone().strftime('%d-%m-%Y %I:%M:%S %p')}")
    print()
    print("Commands:")
    print("  update  - capture and send FO + IFO immediately")
    print("  exit    - stop the reporter")
    print()
    print("Waiting for the next scheduled hour...")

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
        print("\nStopping reporter...")
    finally:
        scheduler.shutdown(wait=True)
        _browser_executor.shutdown(wait=True)
        print("Reporter stopped.")


if __name__ == "__main__":
    main()
