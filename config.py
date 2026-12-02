from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
CHROME_EXE = Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe")
SOURCE_USER_DATA = Path(r"C:\Users\ykhan\AppData\Local\Google\Chrome\User Data")
SOURCE_PROFILE_NAME = "Profile 1"
AUTOMATION_USER_DATA = BASE_DIR / "automation_user_data"

URLS = {
    "FO": "https://inventorydb-eta.vercel.app/attention?type=&role=FO&city=Kolhapur",
    "IFO": "https://inventorydb-eta.vercel.app/attention?type=&role=IFO&city=Kolhapur",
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
