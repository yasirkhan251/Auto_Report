import logging
import threading
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from zoneinfo import ZoneInfo

from apscheduler.schedulers.background import BackgroundScheduler

from config import LOG_DIR, LOG_FILE
from screenshot import capture_all
from whatsapp_sender import send_images, send_failure_alert
from alerting import send_failure_call

TIMEZONE = "Asia/Kolkata"
SCHEDULE_HOURS = (0, 3, 6, 9, 12, 15, 18, 21)

LOG_DIR.mkdir(parents=True, exist_ok=True)
logging.basicConfig(
    filename=LOG_FILE,
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)

_browser_executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="report-browser")
_cycle_lock = threading.Lock()


def _log_tail(max_lines=60):
    try:
        lines = LOG_FILE.read_text(encoding="utf-8", errors="replace").splitlines()
        return "\n".join(lines[-max_lines:]) or "Log file is empty."
    except OSError as exc:
        return f"Could not read reporter log: {exc}"


def _execute_cycle(trigger="scheduled"):
    logging.info("Starting %s report cycle", trigger)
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

    except Exception as exc:
        logging.exception("Report cycle failed")
        now = datetime.now(ZoneInfo(TIMEZONE)).strftime("%d-%m-%Y %I:%M:%S %p IST")
        message = (
            "AUTO REPORT FAILURE\n"
            f"City: {__import__('config').LOCATION_NAME}\n"
            f"Trigger: {trigger}\n"
            f"Time: {now}\n"
            f"Error: {type(exc).__name__}: {exc}\n\n"
            "Recent log entries:\n"
            f"{_log_tail()}"
        )
        print("Report failed. Sending personal WhatsApp and phone alerts...")

        # Keep notification channels independent: failure in one must not block the other.
        try:
            send_failure_alert(message, LOG_FILE)
            logging.info("Personal WhatsApp failure alert submitted")
        except Exception:
            logging.exception("Could not send personal WhatsApp failure alert")

        try:
            if send_failure_call(message):
                logging.info("Failure phone call requested")
            else:
                logging.warning("Failure phone call not configured; skipped")
        except Exception:
            logging.exception("Could not initiate failure phone call")

        print("Report failed. Check logs/reporter.log and notification status.")
        return False


def run_cycle(trigger="manual"):
    if not _cycle_lock.acquire(blocking=False):
        message = "A report cycle is already running; this request was skipped."
        logging.warning(message)
        print(message)
        return False
    try:
        return _browser_executor.submit(_execute_cycle, trigger).result()
    finally:
        _cycle_lock.release()


def main():
    scheduler = BackgroundScheduler(timezone=TIMEZONE)
    scheduler.add_job(
        run_cycle,
        trigger="cron",
        hour=",".join(map(str, SCHEDULE_HOURS)),
        minute=0,
        second=0,
        id="scheduled_report",
        max_instances=1,
        coalesce=True,
        misfire_grace_time=300,
    )
    scheduler.start()

    print("Instawork Auto Reporter is running (Asia/Kolkata).")
    print("Scheduled updates: 12 AM, 3 AM, 6 AM, 9 AM, 12 PM, 3 PM, 6 PM, 9 PM.")
    print("Commands: update = run immediately | exit = stop")
    job = scheduler.get_job("scheduled_report")
    if job and job.next_run_time:
        print(f"Next automatic update: {job.next_run_time.strftime('%d-%m-%Y %I:%M:%S %p %Z')}")

    try:
        while True:
            try:
                command = input("\nAuto Reporter> ").strip().lower()
            except EOFError:
                break
            if command == "update":
                run_cycle("manual")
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
