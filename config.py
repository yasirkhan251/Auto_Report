import json
from pathlib import Path
from urllib.parse import urlencode

BASE_DIR = Path(__file__).resolve().parent
CHROME_EXE = Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe")

# Location settings live in config.json so teams can change cities without
# editing Python source files.
CONFIG_FILE = BASE_DIR / "config.json"
if not CONFIG_FILE.is_file():
    raise FileNotFoundError(
        f"Missing {CONFIG_FILE}. Create config.json with "
        '{"location_name": "Kolhapur", "location_short": "KOL"}.'
    )

with CONFIG_FILE.open("r", encoding="utf-8") as file:
    APP_SETTINGS = json.load(file)

LOCATION_NAME = str(APP_SETTINGS.get("location_name", "")).strip()
LOCATION_SHORT = str(APP_SETTINGS.get("location_short", "")).strip().upper()

if not LOCATION_NAME or not LOCATION_SHORT:
    raise ValueError(
        "config.json must contain non-empty 'location_name' and 'location_short' values."
    )

# Fresh, dedicated Chrome user-data directory.
# This is NOT copied from the office profile and is excluded from Git.
AUTOMATION_USER_DATA = BASE_DIR / "automation_user_data"

DASHBOARD_BASE_URL = "https://irl-inventory-instawork.replit.app/attention"
URLS = {
    role: f"{DASHBOARD_BASE_URL}?{urlencode({'type': '', 'role': role, 'city': LOCATION_NAME})}"
    for role in ("FO", "IFO")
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
