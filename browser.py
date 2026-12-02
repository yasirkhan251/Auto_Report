from playwright.sync_api import sync_playwright

from config import AUTOMATION_USER_DATA, CHROME_EXE


def open_browser():
    """Launch the dedicated persistent Chrome user-data directory."""
    if not CHROME_EXE.exists():
        raise FileNotFoundError(f"Chrome was not found: {CHROME_EXE}")

    AUTOMATION_USER_DATA.mkdir(parents=True, exist_ok=True)

    playwright = sync_playwright().start()
    try:
        # No --profile-directory argument: this directory's Default profile
        # is the dedicated automation profile initialized by setup_profile.py.
        context = playwright.chromium.launch_persistent_context(
            user_data_dir=str(AUTOMATION_USER_DATA),
            executable_path=str(CHROME_EXE),
            headless=False,
            viewport={"width": 1600, "height": 1000},
            args=["--no-first-run", "--start-maximized"],
        )
        return playwright, context
    except Exception:
        playwright.stop()
        raise
