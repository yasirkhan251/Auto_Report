from playwright.sync_api import sync_playwright
from config import AUTOMATION_USER_DATA, CHROME_EXE, SOURCE_PROFILE_NAME


def open_browser():
    if not CHROME_EXE.exists():
        raise FileNotFoundError(f"Chrome was not found: {CHROME_EXE}")
    if not (AUTOMATION_USER_DATA / SOURCE_PROFILE_NAME).exists():
        raise RuntimeError("Run python setup_profile.py before starting automation.")

    playwright = sync_playwright().start()
    try:
        context = playwright.chromium.launch_persistent_context(
            user_data_dir=str(AUTOMATION_USER_DATA),
            executable_path=str(CHROME_EXE),
            headless=False,
            viewport={"width": 1600, "height": 1000},
            args=[f"--profile-directory={SOURCE_PROFILE_NAME}", "--start-maximized"],
        )
        return playwright, context
    except Exception:
        playwright.stop()
        raise
