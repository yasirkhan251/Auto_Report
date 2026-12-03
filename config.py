from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
CHROME_EXE = Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe")

# Fresh, dedicated Chrome user-data directory.
# This is NOT copied from the office profile and is excluded from Git.
AUTOMATION_USER_DATA = BASE_DIR / "automation_user_data"

URLS = {
    "FO": "https://irl-inventory-instawork.replit.app/attention?type=&role=FO&city=Kolhapur",
    "IFO": "https://irl-inventory-instawork.replit.app/attention?type=&role=IFO&city=Kolhapur",
}
SCREENSHOT_DIRS = {
    "FO": BASE_DIR / "screenshots" / "FO",
    "IFO": BASE_DIR / "screenshots" / "IFO",
}
LOG_DIR = BASE_DIR / "logs"
LOG_FILE = LOG_DIR / "reporter.log"

SCHEDULE_MINUTE = 0
PAGE_LOAD_TIMEOUT_MS = 60_000
POST_LOAD_WAIT_MS = 5_000
